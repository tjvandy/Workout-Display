import asyncio
import json
import logging
import os
import socket
import subprocess
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.ble_hr import BleHeartRateSource
from app.hr_source import MockHeartRateSource
from app.hr_zones import HrZoneConfig
from app.settings_store import load_settings, save_settings
from app.timer_state import TimerState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")

BASE_DIR = Path(__file__).resolve().parent.parent
BROADCAST_INTERVAL_SECONDS = 1.0

app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

timer = TimerState()
hr_source = MockHeartRateSource() if os.environ.get("USE_MOCK_HR") == "1" else BleHeartRateSource()
hr_zones = HrZoneConfig()
connections: list[WebSocket] = []

# Highest BPM seen since this process started — deliberately not persisted;
# it's a live "this session" stat, not a durable setting.
max_hr_seen: Optional[int] = None


def _apply_persisted_settings() -> None:
    """Restores admin-configured settings from the last session. Never
    touches live session state (running/current round/etc.) — those always
    start fresh, only the configured values carry over."""
    data = load_settings()
    if not data:
        return

    timer_data = data.get("timer", {})
    timer.mode = timer_data.get("mode", timer.mode)
    timer.duration_seconds = timer_data.get("duration_seconds", timer.duration_seconds)
    timer.round_duration_seconds = timer_data.get("round_duration_seconds", timer.round_duration_seconds)
    timer.rest_duration_seconds = timer_data.get("rest_duration_seconds", timer.rest_duration_seconds)
    timer.total_rounds = timer_data.get("total_rounds", timer.total_rounds)
    timer.beep_enabled = timer_data.get("beep_enabled", timer.beep_enabled)
    if "countdown_presets" in timer_data:
        timer.countdown_presets = timer_data["countdown_presets"]
    if "emom_presets" in timer_data:
        timer.emom_presets = timer_data["emom_presets"]

    zones_data = data.get("hr_zones", {})
    hr_zones.blue_max = zones_data.get("blue_max", hr_zones.blue_max)
    hr_zones.green_max = zones_data.get("green_max", hr_zones.green_max)
    hr_zones.yellow_max = zones_data.get("yellow_max", hr_zones.yellow_max)


def _persist_settings() -> None:
    save_settings(
        {
            "timer": {
                "mode": timer.mode,
                "duration_seconds": timer.duration_seconds,
                "round_duration_seconds": timer.round_duration_seconds,
                "rest_duration_seconds": timer.rest_duration_seconds,
                "total_rounds": timer.total_rounds,
                "beep_enabled": timer.beep_enabled,
                "countdown_presets": timer.countdown_presets,
                "emom_presets": timer.emom_presets,
            },
            "hr_zones": hr_zones.snapshot(),
        }
    )


_apply_persisted_settings()


@app.on_event("startup")
async def on_startup() -> None:
    asyncio.create_task(hr_source.run())
    asyncio.create_task(broadcast_loop())


async def broadcast_loop() -> None:
    while True:
        await broadcast_state()
        await asyncio.sleep(BROADCAST_INTERVAL_SECONDS)


def get_lan_ip() -> str:
    """Best-effort LAN IP for this machine, for display on the admin page.
    Uses a UDP "connect" (no packets sent) purely to ask the OS which local
    interface/address would route to the internet."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        sock.close()


def current_payload() -> str:
    global max_hr_seen
    bpm = hr_source.bpm
    if bpm is not None and (max_hr_seen is None or bpm > max_hr_seen):
        max_hr_seen = bpm
    return json.dumps(
        {
            "timer": timer.snapshot(),
            "heart_rate": bpm,
            "hr_status": hr_source.status,
            "hr_device": hr_source.device_name,
            "hr_zone": hr_zones.zone_for(bpm),
            "hr_zone_config": hr_zones.snapshot(),
            "max_heart_rate": max_hr_seen,
        }
    )


async def broadcast_state() -> None:
    payload = current_payload()
    dead: list[WebSocket] = []
    for ws in connections:
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        connections.remove(ws)


LOCAL_HOSTS = ("127.0.0.1", "::1")


def quit_kiosk(client_host: Optional[str]) -> None:
    """Closes the kiosk browser window (the backend keeps running). Only
    honored for requests originating on the Pi itself, so a LAN device
    viewing the display page remotely can't close someone else's kiosk."""
    if client_host not in LOCAL_HOSTS:
        logger.warning("ignoring quit_kiosk from non-local client: %s", client_host)
        return
    logger.info("quit_kiosk requested locally, closing the kiosk browser")
    subprocess.run(["pkill", "-f", "chromium"], check=False)


SETTINGS_ACTIONS = {
    "set_mode",
    "set_duration",
    "set_emom_config",
    "set_beep_enabled",
    "set_hr_zones",
    "save_countdown_preset",
    "load_countdown_preset",
    "save_emom_preset",
    "load_emom_preset",
}


def handle_action(msg: dict, client_host: Optional[str] = None) -> None:
    action = msg.get("action")
    if action == "start":
        timer.start()
    elif action == "pause":
        timer.pause()
    elif action == "reset":
        timer.reset()
    elif action == "set_mode":
        timer.set_mode(msg["mode"])
    elif action == "set_duration":
        timer.set_duration(float(msg["seconds"]))
    elif action == "set_emom_config":
        timer.set_emom_config(
            round_duration_seconds=_optional_float(msg.get("round_duration_seconds")),
            rest_duration_seconds=_optional_float(msg.get("rest_duration_seconds")),
            total_rounds=_optional_int(msg.get("total_rounds")),
        )
    elif action == "set_beep_enabled":
        timer.set_beep_enabled(bool(msg["enabled"]))
    elif action == "ble_reconnect":
        hr_source.request_reconnect()
    elif action == "set_hr_zones":
        hr_zones.set_thresholds(
            blue_max=int(msg["blue_max"]),
            green_max=int(msg["green_max"]),
            yellow_max=int(msg["yellow_max"]),
        )
    elif action == "save_countdown_preset":
        timer.save_countdown_preset(int(msg["index"]), float(msg["seconds"]))
    elif action == "load_countdown_preset":
        timer.load_countdown_preset(int(msg["index"]))
    elif action == "save_emom_preset":
        timer.save_emom_preset(
            int(msg["index"]),
            round_duration_seconds=float(msg["round_duration_seconds"]),
            rest_duration_seconds=float(msg["rest_duration_seconds"]),
            total_rounds=int(msg["total_rounds"]),
        )
    elif action == "load_emom_preset":
        timer.load_emom_preset(int(msg["index"]))
    elif action == "quit_kiosk":
        quit_kiosk(client_host)
    else:
        logger.warning("unknown ws action: %r", action)
        return

    if action in SETTINGS_ACTIONS:
        _persist_settings()


def _optional_float(value) -> Optional[float]:
    return None if value is None else float(value)


def _optional_int(value) -> Optional[int]:
    return None if value is None else int(value)


@app.get("/", response_class=HTMLResponse)
async def display(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "display.html")


@app.get("/admin", response_class=HTMLResponse)
async def admin(request: Request) -> HTMLResponse:
    context = {"lan_ip": get_lan_ip(), "port": request.url.port or 8000}
    return templates.TemplateResponse(request, "admin.html", context)


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    connections.append(websocket)
    client_host = websocket.client.host if websocket.client else None
    await websocket.send_text(current_payload())
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                handle_action(json.loads(raw), client_host)
            except (ValueError, KeyError, TypeError) as exc:
                logger.warning("bad ws message %r: %s", raw, exc)
            await broadcast_state()
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in connections:
            connections.remove(websocket)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
