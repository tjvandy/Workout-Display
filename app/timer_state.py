"""Authoritative workout timer state machine.

Pure logic, no I/O — uses time.monotonic() so it can't be perturbed by
wall-clock/NTP adjustments. Safe to call from a single asyncio event loop.

Three modes:
  - stopwatch: counts up from zero, no end.
  - countdown: counts down from a configurable duration, stops at zero.
  - emom: cycles through `total_rounds` rounds of round_duration_seconds
    "work" followed by rest_duration_seconds "rest" (no trailing rest after
    the final round), then finishes.
"""

import time
from typing import Literal, Optional

Mode = Literal["stopwatch", "countdown", "emom"]
Phase = Literal["work", "rest", "done"]


class TimerState:
    def __init__(self) -> None:
        self.mode: Mode = "stopwatch"
        self.running: bool = False
        self.duration_seconds: float = 60.0

        self.round_duration_seconds: float = 40.0
        self.rest_duration_seconds: float = 20.0
        self.total_rounds: int = 10
        self.current_round: int = 1
        self.phase: Phase = "work"

        self.beep_enabled: bool = True

        self.countdown_presets: list = [60.0, 300.0, 600.0]
        self.emom_presets: list = [
            {"round_duration_seconds": 40.0, "rest_duration_seconds": 20.0, "total_rounds": 10},
            {"round_duration_seconds": 30.0, "rest_duration_seconds": 15.0, "total_rounds": 8},
            {"round_duration_seconds": 45.0, "rest_duration_seconds": 15.0, "total_rounds": 12},
        ]

        self._banked_seconds: float = 0.0
        self._run_started_at: Optional[float] = None

    def _elapsed_since_start(self) -> float:
        if self._run_started_at is None:
            return 0.0
        return time.monotonic() - self._run_started_at

    def _elapsed_in_phase(self) -> float:
        return self._banked_seconds + (self._elapsed_since_start() if self.running else 0.0)

    def _phase_duration(self) -> float:
        if self.phase == "work":
            return self.round_duration_seconds
        if self.phase == "rest":
            return self.rest_duration_seconds
        return 0.0

    def _advance_emom(self) -> None:
        """Roll the phase/round forward past any elapsed phase boundaries."""
        while self.phase != "done":
            duration = self._phase_duration()
            elapsed = self._elapsed_in_phase()
            if elapsed < duration:
                return
            overflow = elapsed - duration
            if self.phase == "work":
                if self.current_round >= self.total_rounds:
                    self.phase = "done"
                    self.running = False
                    self._banked_seconds = 0.0
                    self._run_started_at = None
                    return
                self.phase = "rest"
            else:  # rest -> next round's work
                self.current_round += 1
                self.phase = "work"
            self._banked_seconds = overflow
            if self.running:
                self._run_started_at = time.monotonic()

    def snapshot(self) -> dict:
        """Current display state. May advance phases/rounds or stop a
        finished countdown/EMOM as a side effect."""
        if self.mode == "countdown":
            elapsed = self._elapsed_in_phase()
            remaining = self.duration_seconds - elapsed
            if remaining <= 0:
                remaining = 0.0
                if self.running:
                    self.running = False
                    self._banked_seconds = self.duration_seconds
                    self._run_started_at = None
            return {
                "mode": self.mode,
                "running": self.running,
                "seconds": round(remaining, 1),
                "duration_seconds": self.duration_seconds,
                "beep_enabled": self.beep_enabled,
                "presets": list(self.countdown_presets),
            }

        if self.mode == "emom":
            self._advance_emom()
            remaining = 0.0 if self.phase == "done" else self._phase_duration() - self._elapsed_in_phase()
            return {
                "mode": self.mode,
                "running": self.running,
                "seconds": round(max(0.0, remaining), 1),
                "phase": self.phase,
                "current_round": self.current_round,
                "total_rounds": self.total_rounds,
                "round_duration_seconds": self.round_duration_seconds,
                "rest_duration_seconds": self.rest_duration_seconds,
                "beep_enabled": self.beep_enabled,
                "presets": [dict(p) for p in self.emom_presets],
            }

        return {
            "mode": self.mode,
            "running": self.running,
            "seconds": round(self._elapsed_in_phase(), 1),
            "duration_seconds": None,
            "beep_enabled": self.beep_enabled,
        }

    def start(self) -> None:
        if self.running:
            return
        if self.mode == "countdown" and self._banked_seconds >= self.duration_seconds:
            self._banked_seconds = 0.0
        if self.mode == "emom" and self.phase == "done":
            self.current_round = 1
            self.phase = "work"
            self._banked_seconds = 0.0
        self.running = True
        self._run_started_at = time.monotonic()

    def pause(self) -> None:
        if not self.running:
            return
        self._banked_seconds += self._elapsed_since_start()
        self.running = False
        self._run_started_at = None

    def reset(self) -> None:
        self.running = False
        self._banked_seconds = 0.0
        self._run_started_at = None
        if self.mode == "emom":
            self.current_round = 1
            self.phase = "work"

    def set_mode(self, mode: str) -> None:
        if mode not in ("stopwatch", "countdown", "emom"):
            raise ValueError(f"invalid mode: {mode!r}")
        self.mode = mode  # type: ignore[assignment]
        self.reset()

    def set_duration(self, seconds: float) -> None:
        if self.running:
            raise ValueError("cannot change duration while the timer is running")
        if seconds <= 0:
            raise ValueError("duration must be positive")
        self.duration_seconds = seconds
        self.reset()

    def set_beep_enabled(self, enabled: bool) -> None:
        self.beep_enabled = bool(enabled)

    def set_emom_config(
        self,
        round_duration_seconds: Optional[float] = None,
        rest_duration_seconds: Optional[float] = None,
        total_rounds: Optional[int] = None,
    ) -> None:
        if self.running:
            raise ValueError("cannot change EMOM settings while the timer is running")
        if round_duration_seconds is not None:
            if round_duration_seconds <= 0:
                raise ValueError("round duration must be positive")
            self.round_duration_seconds = round_duration_seconds
        if rest_duration_seconds is not None:
            if rest_duration_seconds < 0:
                raise ValueError("rest duration cannot be negative")
            self.rest_duration_seconds = rest_duration_seconds
        if total_rounds is not None:
            if total_rounds <= 0:
                raise ValueError("total rounds must be positive")
            self.total_rounds = int(total_rounds)
        self.reset()

    def _check_preset_index(self, index: int, presets: list) -> None:
        if not (0 <= index < len(presets)):
            raise ValueError(f"invalid preset index: {index!r}")

    def save_countdown_preset(self, index: int, seconds: float) -> None:
        self._check_preset_index(index, self.countdown_presets)
        if seconds <= 0:
            raise ValueError("duration must be positive")
        self.countdown_presets[index] = seconds

    def load_countdown_preset(self, index: int) -> None:
        self._check_preset_index(index, self.countdown_presets)
        self.set_duration(self.countdown_presets[index])

    def save_emom_preset(
        self,
        index: int,
        round_duration_seconds: float,
        rest_duration_seconds: float,
        total_rounds: int,
    ) -> None:
        self._check_preset_index(index, self.emom_presets)
        if round_duration_seconds <= 0:
            raise ValueError("round duration must be positive")
        if rest_duration_seconds < 0:
            raise ValueError("rest duration cannot be negative")
        if total_rounds <= 0:
            raise ValueError("total rounds must be positive")
        self.emom_presets[index] = {
            "round_duration_seconds": round_duration_seconds,
            "rest_duration_seconds": rest_duration_seconds,
            "total_rounds": int(total_rounds),
        }

    def load_emom_preset(self, index: int) -> None:
        self._check_preset_index(index, self.emom_presets)
        self.set_emom_config(**self.emom_presets[index])
