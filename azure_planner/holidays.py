"""Holiday suggestions from feriadosapi.com."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import threading
import time
from datetime import date, datetime
from urllib.parse import urlencode

from .config import AppError, normalize_feriados_city_code

FERIADOS_API_URL = "https://feriadosapi.com/api/v1/feriados/cidade"
HOLIDAY_CACHE_TTL_SECONDS = 6 * 60 * 60
_HOLIDAY_CACHE = {}
_HOLIDAY_CACHE_LOCK = threading.Lock()
_HOLIDAY_YEAR_LOCKS = {}


class HolidayApiError(AppError):
    def __init__(self, message, retryable):
        super().__init__(message)
        self.retryable = retryable


def _http_error_message(status, payload):
    error_code = str(payload.get("error_code", "")) if isinstance(payload, dict) else ""
    if status == 403 and error_code == "1010":
        return HolidayApiError(
            "A Feriados API bloqueou esta conexão (Cloudflare 1010). O provedor precisa liberar o cliente HTTP usado pela aplicação.",
            retryable=False,
        )
    if status == 401:
        return HolidayApiError("O token da Feriados API foi recusado. Confira ou atualize o token em Configurações.", retryable=False)
    if status == 403:
        return HolidayApiError("O token não tem permissão para consultar feriados nacionais.", retryable=False)
    if status == 429:
        return HolidayApiError("A Feriados API atingiu o limite de consultas. Aguarde e tente novamente.", retryable=True)
    if status >= 500:
        return HolidayApiError("A Feriados API está temporariamente indisponível. Tente novamente.", retryable=True)
    return HolidayApiError(f"A Feriados API recusou a consulta (HTTP {status}). Confira as configurações.", retryable=False)


def _curl_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _curl_get_json(url, token):
    curl = shutil.which("curl")
    if not curl:
        raise AppError("O comando curl não foi encontrado. Instale o curl para consultar feriados.")
    curl_config = (
        f"url = {_curl_quote(url)}\n"
        f"header = {_curl_quote(f'X-API-Key: {token}')}\n"
        f"header = {_curl_quote('Accept: application/json')}\n"
    )
    try:
        response = subprocess.run(
            [curl, "--silent", "--show-error", "--config", "-", "--connect-timeout", "5", "--max-time", "12", "--write-out", "\\n%{http_code}"],
            input=curl_config,
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AppError("Não foi possível executar o curl para consultar a Feriados API.") from exc

    body, separator, status_text = response.stdout.rpartition("\n")
    if not separator or not status_text.strip().isdigit():
        raise AppError("Falha de conexão ao consultar feriados na Feriados API.")
    status = int(status_text.strip())
    if status < 200 or status >= 300:
        try:
            error_payload = json.loads(body)
        except json.JSONDecodeError:
            error_payload = {}
        raise _http_error_message(status, error_payload)
    if response.returncode:
        raise AppError("Falha de conexão ao consultar feriados na Feriados API.")
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise AppError("A Feriados API retornou uma resposta inesperada.") from exc


def holidays_for_period(config, start_value, finish_value):
    token = str(config.get("feriados_api_token") or "").strip()
    if not token:
        raise AppError("Configure o token da Feriados API em Configurações para consultar feriados.")
    try:
        start = date.fromisoformat(str(start_value))
        finish = date.fromisoformat(str(finish_value))
    except (TypeError, ValueError) as exc:
        raise AppError("Informe um período válido para consultar feriados.") from exc
    if start > finish or (finish - start).days > 3650:
        raise AppError("O período para consulta de feriados é inválido ou excede 10 anos.")

    city_code = normalize_feriados_city_code(config.get("feriados_api_city_code"), fallback=True)
    holidays = []
    for year in range(start.year, finish.year + 1):
        holidays.extend(_holidays_for_year(token, city_code, year))
    return [
        item for item in holidays
        if start.isoformat() <= item["date"] <= finish.isoformat()
    ]


def _holidays_for_year(token, city_code, year):
    cache_key = (city_code, year, hashlib.sha256(token.encode("utf-8")).hexdigest())
    with _HOLIDAY_CACHE_LOCK:
        year_lock = _HOLIDAY_YEAR_LOCKS.setdefault(cache_key, threading.Lock())
        cached = _HOLIDAY_CACHE.get(cache_key)
        if cached and cached[0] > time.monotonic():
            return list(cached[1])

    # Prevent duplicate provider requests when parallel drafts ask for the same year.
    with year_lock:
        with _HOLIDAY_CACHE_LOCK:
            cached = _HOLIDAY_CACHE.get(cache_key)
            if cached and cached[0] > time.monotonic():
                return list(cached[1])

        url = f"{FERIADOS_API_URL}/{city_code}?{urlencode({'ano': year})}"
        payload = _curl_get_json(url, token)
        holidays = _parse_year_holidays(payload, year)
        with _HOLIDAY_CACHE_LOCK:
            _HOLIDAY_CACHE[cache_key] = (time.monotonic() + HOLIDAY_CACHE_TTL_SECONDS, tuple(holidays))
        return list(holidays)


def _parse_year_holidays(payload, year):
    holidays = payload.get("feriados") if isinstance(payload, dict) else None
    if not isinstance(holidays, list):
        raise AppError("A Feriados API retornou uma resposta inesperada.")
    results = []
    for item in holidays:
        if not isinstance(item, dict):
            continue
        raw_date, name = item.get("data"), item.get("nome")
        if not raw_date or not name:
            continue
        try:
            holiday_date = datetime.strptime(str(raw_date), "%d/%m/%Y").date()
        except ValueError:
            try:
                holiday_date = date.fromisoformat(str(raw_date))
            except ValueError:
                continue
        if holiday_date.year == year:
            results.append({"date": holiday_date.isoformat(), "name": str(name)})
    results.sort(key=lambda item: (item["date"], item["name"].casefold()))
    return results
