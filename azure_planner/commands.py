"""Azure CLI execution and in-memory command history."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import threading
from datetime import datetime, timedelta
from logging.handlers import BaseRotatingHandler
from pathlib import Path

from .config import AppError, load_config

COMMAND_LOG_LOCK = threading.Lock()
COMMAND_LOG = []
COMMAND_LOG_LIMIT = 200
COMMAND_RESPONSE_LIMIT = 100_000
COMMAND_LOG_ID = 0
COMMAND_LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "azure-planner.log"
PENDING_COMMANDS = {}
_PERSISTENT_LOG_LOCK = threading.Lock()
_PERSISTENT_LOGGER = logging.getLogger("azure_planner.cli_history")
_PERSISTENT_HANDLER = None
_PERSISTENT_SETTINGS = None


def _delete_expired_logs(path, retention_days):
    cutoff = datetime.now().timestamp() - timedelta(days=retention_days).total_seconds()
    candidates = [path, *path.parent.glob(f"{path.name}.*.log")]
    for candidate in candidates:
        try:
            if candidate.stat().st_mtime < cutoff:
                candidate.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            logging.getLogger(__name__).warning("Não foi possível remover log expirado: %s", candidate.name)


class SizeAndAgeRotatingFileHandler(BaseRotatingHandler):
    """Rotate command-history files by size and delete files past their age limit."""

    def __init__(self, filename, max_bytes, retention_days):
        self.max_bytes = max_bytes
        self.retention = timedelta(days=retention_days)
        self.path = Path(filename)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._delete_expired()
        super().__init__(str(self.path), mode="a", encoding="utf-8", delay=False)

    def shouldRollover(self, record):
        if self.stream is None:
            self.stream = self._open()
        current_size = self.path.stat().st_size if self.path.exists() else 0
        if current_size == 0:
            return False
        message = self.format(record) + self.terminator
        return current_size + len(message.encode(self.encoding or "utf-8")) > self.max_bytes

    def doRollover(self):
        if self.stream:
            self.stream.flush()
            self.stream.close()
            self.stream = None
        if self.path.exists() and self.path.stat().st_size:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            rotated = self.path.with_name(f"{self.path.name}.{stamp}.log")
            suffix = 1
            while rotated.exists():
                rotated = self.path.with_name(f"{self.path.name}.{stamp}.{suffix}.log")
                suffix += 1
            os.replace(self.path, rotated)
        self.stream = self._open()
        self._delete_expired()

    def _delete_expired(self):
        _delete_expired_logs(self.path, self.retention.days)


def prune_persistent_logs():
    """Apply the configured age limit when the local application starts."""
    config = load_config()
    COMMAND_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _delete_expired_logs(COMMAND_LOG_PATH, config["log_retention_days"])


def _write_persistent_entry(entry):
    global _PERSISTENT_HANDLER, _PERSISTENT_SETTINGS
    config = load_config()
    settings = (
        str(COMMAND_LOG_PATH),
        config["log_max_size_mb"] * 1024 * 1024,
        config["log_retention_days"],
    )
    with _PERSISTENT_LOG_LOCK:
        if settings != _PERSISTENT_SETTINGS:
            if _PERSISTENT_HANDLER:
                _PERSISTENT_LOGGER.removeHandler(_PERSISTENT_HANDLER)
                _PERSISTENT_HANDLER.close()
            _PERSISTENT_HANDLER = SizeAndAgeRotatingFileHandler(
                COMMAND_LOG_PATH, settings[1], settings[2],
            )
            _PERSISTENT_HANDLER.setFormatter(logging.Formatter("%(message)s"))
            _PERSISTENT_LOGGER.addHandler(_PERSISTENT_HANDLER)
            _PERSISTENT_LOGGER.setLevel(logging.INFO)
            _PERSISTENT_LOGGER.propagate = False
            _PERSISTENT_SETTINGS = settings
        _PERSISTENT_LOGGER.info(json.dumps(entry, ensure_ascii=False))


def close_persistent_log():
    """Close the active file handler when the local server shuts down."""
    global _PERSISTENT_HANDLER, _PERSISTENT_SETTINGS
    with _PERSISTENT_LOG_LOCK:
        if _PERSISTENT_HANDLER:
            _PERSISTENT_LOGGER.removeHandler(_PERSISTENT_HANDLER)
            _PERSISTENT_HANDLER.close()
            _PERSISTENT_HANDLER = None
            _PERSISTENT_SETTINGS = None

def az_available():
    return shutil.which("az") is not None


def display_command(args, redact=True):
    """Return a useful command preview, optionally hiding identifying values."""
    if not redact:
        return "az " + " ".join(str(arg) for arg in args)
    safe = []
    redact_next = None
    for arg in args:
        if redact_next:
            marker = redact_next
            redact_next = None
            if marker == "<campos>" and not arg.startswith("--"):
                safe.append(marker)
                redact_next = marker
                continue
            if marker != "<campos>":
                safe.append(marker)
                continue
        if arg.startswith(("project=", "team=")):
            safe.append(arg.split("=", 1)[0] + "=<redigido>")
            continue
        if arg in ("--org", "--project", "--team"):
            safe.append(arg)
            redact_next = "<redigido>"
        elif arg == "--wiql":
            safe.append(arg)
            redact_next = "<consulta WIQL>"
        elif arg == "--fields":
            safe.append(arg)
            redact_next = "<campos>"
        elif arg in ("--title", "--description", "--assigned-to", "--area", "--iteration", "--target-id", "--id"):
            safe.append(arg)
            redact_next = "<redigido>"
        else:
            safe.append(str(arg))
    return "az " + " ".join(safe)


def command_started(args):
    global COMMAND_LOG_ID
    with COMMAND_LOG_LOCK:
        COMMAND_LOG_ID += 1
        entry = {
            "id": COMMAND_LOG_ID,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "command": display_command(args),
            "_sensitive_command": display_command(args, redact=False),
            "status": "running",
            "duration_ms": None,
            "result": "Em execução",
            "_response": None,
        }
        COMMAND_LOG.append(entry)
        PENDING_COMMANDS[COMMAND_LOG_ID] = {
            "timestamp": entry["timestamp"],
            "command": display_command(args, redact=False),
        }
        del COMMAND_LOG[:-COMMAND_LOG_LIMIT]
        return entry["id"]


def command_finished(entry_id, status, result, started_at, response=None, exit_code=None):
    duration = round((datetime.now().timestamp() - started_at) * 1000)
    finished_at = datetime.now().astimezone().isoformat(timespec="seconds")
    full_response = None if response is None else str(response)
    with COMMAND_LOG_LOCK:
        pending = PENDING_COMMANDS.pop(entry_id, None)
        entry = next((item for item in COMMAND_LOG if item["id"] == entry_id), None)
        if entry:
            entry.update({"status": status, "duration_ms": duration, "result": result})
            if full_response is not None:
                entry["_response"] = full_response
                if len(full_response) > COMMAND_RESPONSE_LIMIT:
                    entry["_response"] = full_response[:COMMAND_RESPONSE_LIMIT] + "\n… retorno truncado no limite do console."
    if pending:
        try:
            _write_persistent_entry({
                **pending,
                "finished_at": finished_at,
                "duration_ms": duration,
                "status": status,
                "exit_code": exit_code,
                "result": result,
                "response": full_response,
            })
        except OSError as exc:
            logging.getLogger(__name__).exception("Falha ao gravar o histórico persistente de comandos: %s", exc)


def run_az(args, timeout=120):
    if not az_available():
        raise AppError("Azure CLI não encontrado. Instale o Azure CLI e reinicie a aplicação.")
    command = ["az", *args]
    started_at = datetime.now().timestamp()
    log_id = command_started(args)
    try:
        proc = subprocess.run(command, text=True, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        command_finished(log_id, "error", "Tempo limite excedido", started_at, response=exc.stdout)
        raise AppError("O Azure CLI excedeu o tempo limite. Tente novamente.") from exc
    except Exception as exc:
        command_finished(log_id, "error", f"Falha ao iniciar: {type(exc).__name__}", started_at, response=str(exc))
        raise
    if proc.returncode:
        command_finished(log_id, "error", f"Finalizado com código {proc.returncode}", started_at, proc.stdout or proc.stderr, proc.returncode)
        msg = (proc.stderr or proc.stdout).strip()
        if "az login" in msg.lower() or "not logged" in msg.lower() or "authentication" in msg.lower():
            msg = "Sessão do Azure CLI ausente ou expirada. Use o botão Entrar com Microsoft.\n" + msg
        raise AppError(msg[-3500:] or "O Azure CLI retornou um erro.")
    try:
        parsed = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError as exc:
        command_finished(log_id, "error", "Resposta JSON inválida", started_at, proc.stdout, proc.returncode)
        raise AppError("Resposta inesperada do Azure CLI: " + proc.stdout[:500]) from exc
    response = json.dumps(parsed, ensure_ascii=False, indent=2) if proc.stdout.strip() else ""
    command_finished(log_id, "success", f"Concluído com código {proc.returncode}", started_at, response, proc.returncode)
    return parsed
