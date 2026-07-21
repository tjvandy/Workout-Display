"""Mock heart rate source with the same interface as BleHeartRateSource
(bpm/status/device_name properties, request_reconnect(), and an async
run() that runs forever), so the rest of the app — including the browser
UI — can be built and demoed without a Raspberry Pi or a Garmin watch
present.
"""

import asyncio
import math
import random
import time
from typing import Optional


class MockHeartRateSource:
    def __init__(self, base_bpm: int = 130, amplitude: int = 15) -> None:
        self._base = base_bpm
        self._amplitude = amplitude
        self._started_at = time.monotonic()

    @property
    def bpm(self) -> Optional[int]:
        elapsed = time.monotonic() - self._started_at
        wave = math.sin(elapsed / 8.0) * self._amplitude
        noise = random.uniform(-2, 2)
        return round(self._base + wave + noise)

    @property
    def status(self) -> str:
        return "connected"

    @property
    def device_name(self) -> Optional[str]:
        return "Mock Heart Rate Monitor"

    def request_reconnect(self) -> None:
        pass

    async def run(self) -> None:
        while True:
            await asyncio.sleep(3600)
