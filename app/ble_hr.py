"""BLE heart rate source: scans for and connects to a Garmin watch with
Broadcast Heart Rate enabled, using the standard Bluetooth SIG Heart Rate
Service (0x180D) / Heart Rate Measurement characteristic (0x2A37).

BlueZ generally needs a fresh scan immediately before a connect attempt, and
notifications stop firing silently on some disconnects, so this runs a
scan -> connect -> listen loop with backoff rather than a single connect call.
"""

import asyncio
import logging
from typing import Literal, Optional

from bleak import BleakClient, BleakScanner

HEART_RATE_SERVICE_UUID = "0000180d-0000-1000-8000-00805f9b34fb"
HEART_RATE_MEASUREMENT_UUID = "00002a37-0000-1000-8000-00805f9b34fb"

SCAN_TIMEOUT_SECONDS = 15.0
RETRY_DELAY_SECONDS = 5.0

logger = logging.getLogger("ble_hr")

Status = Literal["scanning", "connecting", "connected", "disconnected", "error"]


def parse_heart_rate_measurement(data: bytes) -> int:
    """Decode the GATT Heart Rate Measurement value (Bluetooth SIG spec):
    flags byte bit 0 selects an 8-bit vs 16-bit (little-endian) BPM value."""
    flags = data[0]
    if flags & 0x01:
        return int.from_bytes(data[1:3], byteorder="little")
    return data[1]


class BleHeartRateSource:
    def __init__(self) -> None:
        self._bpm: Optional[int] = None
        self._connected: bool = False
        self._status: Status = "disconnected"
        self._device_name: Optional[str] = None
        self._reconnect_requested = asyncio.Event()

    @property
    def bpm(self) -> Optional[int]:
        return self._bpm if self._connected else None

    @property
    def status(self) -> Status:
        return self._status

    @property
    def device_name(self) -> Optional[str]:
        return self._device_name

    def request_reconnect(self) -> None:
        """Ask the connection loop to drop and immediately retry, instead
        of waiting out its normal retry backoff."""
        self._reconnect_requested.set()

    def _on_notify(self, _handle: int, data: bytearray) -> None:
        try:
            self._bpm = parse_heart_rate_measurement(bytes(data))
        except (IndexError, ValueError):
            logger.exception("failed to parse heart rate measurement: %r", bytes(data))

    async def run(self) -> None:
        """Runs forever: connect, listen until disconnect, retry."""
        while True:
            try:
                await self._connect_and_listen()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("BLE heart rate connection attempt failed")
                self._status = "error"

            self._connected = False
            self._bpm = None
            self._device_name = None

            if self._reconnect_requested.is_set():
                self._reconnect_requested.clear()
                continue

            self._status = "disconnected"
            await asyncio.sleep(RETRY_DELAY_SECONDS)

    async def _connect_and_listen(self) -> None:
        self._status = "scanning"
        logger.info("scanning for a BLE heart rate monitor...")
        device = await BleakScanner.find_device_by_filter(
            lambda _device, adv: HEART_RATE_SERVICE_UUID in (adv.service_uuids or []),
            timeout=SCAN_TIMEOUT_SECONDS,
        )
        if device is None:
            logger.warning("no heart rate monitor found (is Broadcast Heart Rate enabled on the watch?)")
            return

        self._status = "connecting"
        logger.info("connecting to %s (%s)", device.name, device.address)
        async with BleakClient(device) as client:
            await client.start_notify(HEART_RATE_MEASUREMENT_UUID, self._on_notify)
            self._connected = True
            self._status = "connected"
            self._device_name = device.name or device.address
            logger.info("connected, receiving heart rate notifications")
            while client.is_connected:
                if self._reconnect_requested.is_set():
                    logger.info("reconnect requested, dropping current connection")
                    break
                await asyncio.sleep(1.0)
        logger.info("disconnected from heart rate monitor")
