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
    "pbi_type": "Product Backlog Item",
    "task_type": "Task",
}
_CONFIG_LOCK = threading.Lock()


class AppError(Exception):
    """An expected application error safe to return to the local UI."""


def load_config():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return {**DEFAULT_CONFIG, **{key: data[key] for key in DEFAULT_CONFIG if key in data}}
    except (OSError, ValueError):
        return DEFAULT_CONFIG.copy()


def save_config(data):
    clean = {key: data.get(key, DEFAULT_CONFIG[key]) for key in DEFAULT_CONFIG}
    with _CONFIG_LOCK:
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return clean
