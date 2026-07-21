"""Heart-rate zone configuration.

Maps a BPM reading to one of four named zones (blue/green/yellow/red, low to
high intensity) using three admin-editable thresholds. Pure logic, no I/O —
mirrors the style of timer_state.py.
"""

from typing import Optional

Zone = str  # "blue" | "green" | "yellow" | "red"


class HrZoneConfig:
    def __init__(self) -> None:
        self.blue_max: int = 100
        self.green_max: int = 130
        self.yellow_max: int = 160

    def zone_for(self, bpm: Optional[int]) -> Optional[Zone]:
        if bpm is None:
            return None
        if bpm < self.blue_max:
            return "blue"
        if bpm < self.green_max:
            return "green"
        if bpm < self.yellow_max:
            return "yellow"
        return "red"

    def snapshot(self) -> dict:
        return {
            "blue_max": self.blue_max,
            "green_max": self.green_max,
            "yellow_max": self.yellow_max,
        }

    def set_thresholds(self, blue_max: int, green_max: int, yellow_max: int) -> None:
        if not (blue_max < green_max < yellow_max):
            raise ValueError(
                "zone thresholds must be strictly increasing: blue_max < green_max < yellow_max"
            )
        if blue_max <= 0:
            raise ValueError("blue_max must be positive")
        self.blue_max = blue_max
        self.green_max = green_max
        self.yellow_max = yellow_max
