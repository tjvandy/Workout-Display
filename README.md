# Workout Display

Raspberry Pi 4 workout display: current time (top-left corner, 12-hour
format), a start/pause/reset timer (stopwatch, countdown, or EMOM), and live
heart rate read over Bluetooth from a Garmin watch's **Broadcast Heart
Rate** feature, color-coded into admin-editable zones (blue/green/yellow/red,
low to high intensity).

EMOM mode cycles through a configurable number of rounds, each a work period
followed by a rest period (round duration, rest duration, and round count are
all set from the admin page). The final round has no trailing rest — the
timer finishes as soon as the last round's work period ends.

- `/` — fullscreen kiosk display (time, timer, heart rate), with a small
  close (×) button in the top-right corner for touchscreen/mouse use. It
  only actually closes the browser when clicked from the Pi itself — the
  same page viewed remotely from another device on the LAN won't close
  someone else's kiosk.
- `/admin` — reachable from any device on the same LAN via the Pi's IP
  address. No login — anyone on the LAN can control the timer. Split into
  three tabs:
  - **Timer** — mode select and start/pause/reset controls, as above, plus
    a toggle for countdown beeps (30-second warning, a beep each second for
    the last 10, and a distinct cheerful chime when a countdown or EMOM
    phase finishes).
  - **HR** — live BPM (colored by zone), the current BLE connection status
    (scanning/connecting/connected/disconnected/error), the connected
    device's name, a manual **Reconnect** button that drops the current
    BLE connection and retries immediately instead of waiting out the
    normal backoff, and editable blue/green/yellow/red zone thresholds.
  - **Admin** — shows the URL (LAN IP + port) to reach this admin page from
    another device; reserved for future settings/connectivity options.

## How it works

A single FastAPI/uvicorn process serves both pages and pushes live state
(timer + heart rate + BLE status + HR zone) to every connected browser over a
WebSocket at `/ws`. The admin page sends
`start`/`pause`/`reset`/`set_mode`/`set_duration`/`set_emom_config`/`ble_reconnect`/`set_hr_zones`
actions over the same socket. A background task uses `bleak` to scan for and
connect to the watch's standard BLE Heart Rate service (0x180D) and keeps the
latest BPM reading available; it auto-reconnects on drops. A
`deploy/workout-display.desktop` icon is also available for launching the
kiosk display manually, in case autostart doesn't fire — see
[INSTALL.md](INSTALL.md) step 14.

## Local development (no Pi or watch required)

```
python -m venv .venv
.venv/Scripts/activate        # .venv/bin/activate on Linux/macOS
pip install -r requirements.txt

# Run with a simulated heart rate instead of real BLE:
USE_MOCK_HR=1 uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/` and `http://localhost:8000/admin` in two tabs.

Run the unit tests (timer logic only — no hardware involved):

```
pip install pytest
pytest
```

## Deploying to the Raspberry Pi

See [INSTALL.md](INSTALL.md) for the full step-by-step guide, from flashing
the SD card through systemd + kiosk autostart setup and a verification
checklist. No SSH or other remote connection is used anywhere in it — the
project files are copied onto the Pi via the SD card's boot partition, and
every setup command is typed on a terminal running locally on the Pi itself
(monitor/keyboard/mouse plugged directly in).

Updating later can be done the same offline way (see INSTALL.md's
"Updating the app later"), or — if you have Raspberry Pi Connect access —
fully remotely with no physical media at all; see
[REMOTE-UPDATE.md](REMOTE-UPDATE.md).

## Known limitations

- Admin access has no authentication — anyone on the LAN can control the
  timer. Fine for a home/single-user LAN; add auth if the network is shared.
- BLE and kiosk autostart can only be verified on real Pi 4 + Garmin watch
  hardware — this was developed and tested against the mock heart rate
  source described above.
