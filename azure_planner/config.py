"""Application configuration loading and persistence."""

from __future__ import annotations

import json
import os
import re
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
    "sprint_duration": "30d",
    "feriados_api_city_code": "3304557",
    "feriados_api_token": "",
}
LOG_CONFIG_RANGES = {
    "log_max_size_mb": (1, 1024),
    "log_retention_days": (1, 3650),
}
SPRINT_DURATION_PATTERN = re.compile(r"^([1-9]\d*)\s*([dw])$", re.IGNORECASE)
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
        config["sprint_duration"] = normalize_sprint_duration(config["sprint_duration"], fallback=True)
        config["feriados_api_city_code"] = normalize_feriados_city_code(
            config["feriados_api_city_code"], fallback=True
        )
        return config
    except (OSError, ValueError):
        return DEFAULT_CONFIG.copy()


def save_config(data):
    previous = load_config()
    clean = {
        key: data.get(
            key,
            previous.get(key, DEFAULT_CONFIG[key]) if key in ("feriados_api_token", "feriados_api_city_code") else DEFAULT_CONFIG[key],
        )
        for key in DEFAULT_CONFIG
    }
    if data.get("clear_feriados_api_token") is True:
        clean["feriados_api_token"] = ""
    clean["feriados_api_token"] = str(clean["feriados_api_token"] or "").strip()
    if len(clean["feriados_api_token"]) > 512 or any(ord(char) < 32 for char in clean["feriados_api_token"]):
        raise AppError("O token da Feriados API é inválido.")
    clean["feriados_api_city_code"] = normalize_feriados_city_code(clean["feriados_api_city_code"])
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
    clean["sprint_duration"] = normalize_sprint_duration(clean["sprint_duration"])
    with _CONFIG_LOCK:
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return clean


def normalize_sprint_duration(value, fallback=False):
    match = SPRINT_DURATION_PATTERN.fullmatch(str(value).strip())
    if match:
        amount, unit = int(match.group(1)), match.group(2).lower()
        maximum = 3650 if unit == "d" else 520
        if amount <= maximum:
            return f"{amount}{unit}"
    if fallback:
        return DEFAULT_CONFIG["sprint_duration"]
    raise AppError("Duração da Sprint: informe dias ou semanas, por exemplo 30d ou 4w (máximo 3650d ou 520w).")


def normalize_feriados_city_code(value, fallback=False):
    code = str(value or "").strip()
    if not code:
        return DEFAULT_CONFIG["feriados_api_city_code"]
    if re.fullmatch(r"\d{7}", code):
        return code
    if fallback:
        return DEFAULT_CONFIG["feriados_api_city_code"]
    raise AppError("Código IBGE da cidade: informe 7 dígitos.")
