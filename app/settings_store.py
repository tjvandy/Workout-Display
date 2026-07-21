"""Persists the admin-configured timer/HR-zone settings across restarts,
in a JSON file outside the project folder — so a git pull, a re-cloned
project directory, or an SD-card swap never touches it, and it survives
independently of however the code itself gets updated.

Only durable *settings* live here (durations, presets, zone thresholds,
which mode was selected) — never live session state like whether the timer
is currently running or mid-round, which always starts fresh on boot.
"""

import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("settings_store")

SETTINGS_PATH = Path.home() / ".workout-display" / "settings.json"


def load_settings() -> Optional[dict]:
    try:
        with SETTINGS_PATH.open("r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError):
        logger.exception("failed to load persisted settings from %s, ignoring", SETTINGS_PATH)
        return None


def save_settings(data: dict) -> None:
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = SETTINGS_PATH.with_suffix(".tmp")
        with tmp_path.open("w") as f:
            json.dump(data, f, indent=2)
        tmp_path.replace(SETTINGS_PATH)
    except OSError:
        logger.exception("failed to persist settings to %s", SETTINGS_PATH)
