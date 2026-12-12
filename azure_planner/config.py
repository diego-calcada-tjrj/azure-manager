"""Application configuration loading and persistence."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = Path(os.environ.get("AZURE_PLANNER_CONFIG_FILE", ROOT / "config.json"))
DEFAULT_CONFIG = {
    "organization": "",
    "project": "",
    "team": "",
    "area": "eproc\\eproc\\DIDEP",
    "log_max_size_mb": 10,
    "log_retention_days": 30,
}
LOG_CONFIG_RANGES = {
    "log_max_size_mb": (1, 1024),
    "log_retention_days": (1, 3650),
}
_CONFIG_LOCK = threading.Lock()


class AppError(Exception):
    """An expected application error safe to return to the local UI."""


def load_config():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return DEFAULT_CONFIG.copy()
        config = {**DEFAULT_CONFIG, **{key: data[key] for key in DEFAULT_CONFIG if key in data}}
        for key, (minimum, maximum) in LOG_CONFIG_RANGES.items():
            try:
                value = config[key]
                if isinstance(value, bool):
                    raise ValueError
                value = int(value)
                config[key] = value if minimum <= value <= maximum else DEFAULT_CONFIG[key]
            except (TypeError, ValueError):
                config[key] = DEFAULT_CONFIG[key]
        return config
    except (OSError, ValueError):
        return DEFAULT_CONFIG.copy()


def save_config(data):
    clean = {key: data.get(key, DEFAULT_CONFIG[key]) for key in DEFAULT_CONFIG}
    for key, (minimum, maximum) in LOG_CONFIG_RANGES.items():
        value = clean[key]
        if isinstance(value, bool):
            raise AppError(f"{key} precisa ser um número inteiro entre {minimum} e {maximum}.")
        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise AppError(f"{key} precisa ser um número inteiro entre {minimum} e {maximum}.") from exc
        if str(value) != str(clean[key]) or not minimum <= value <= maximum:
            raise AppError(f"{key} precisa ser um número inteiro entre {minimum} e {maximum}.")
        clean[key] = value
    with _CONFIG_LOCK:
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return clean
