"""Azure CLI execution and in-memory command history."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
from datetime import datetime

from .config import AppError

COMMAND_LOG_LOCK = threading.Lock()
COMMAND_LOG = []
COMMAND_LOG_LIMIT = 200
COMMAND_RESPONSE_LIMIT = 100_000
COMMAND_LOG_ID = 0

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
        del COMMAND_LOG[:-COMMAND_LOG_LIMIT]
        return entry["id"]


def command_finished(entry_id, status, result, started_at, response=None):
    duration = round((datetime.now().timestamp() - started_at) * 1000)
    with COMMAND_LOG_LOCK:
        entry = next((item for item in COMMAND_LOG if item["id"] == entry_id), None)
        if entry:
            entry.update({"status": status, "duration_ms": duration, "result": result})
            if response is not None:
                response = str(response)
                if len(response) > COMMAND_RESPONSE_LIMIT:
                    response = response[:COMMAND_RESPONSE_LIMIT] + "\n… retorno truncado no limite do console."
                entry["_response"] = response


def run_az(args, timeout=120):
    if not az_available():
        raise AppError("Azure CLI não encontrado. Instale o Azure CLI e reinicie a aplicação.")
    command = ["az", *args]
    started_at = datetime.now().timestamp()
    log_id = command_started(args)
    try:
        proc = subprocess.run(command, text=True, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        command_finished(log_id, "error", "Tempo limite excedido", started_at)
        raise AppError("O Azure CLI excedeu o tempo limite. Tente novamente.") from exc
    except Exception as exc:
        command_finished(log_id, "error", f"Falha ao iniciar: {type(exc).__name__}", started_at)
        raise
    if proc.returncode:
        command_finished(log_id, "error", f"Finalizado com código {proc.returncode}", started_at, proc.stdout or proc.stderr)
        msg = (proc.stderr or proc.stdout).strip()
        if "az login" in msg.lower() or "not logged" in msg.lower() or "authentication" in msg.lower():
            msg = "Sessão do Azure CLI ausente ou expirada. Use o botão Entrar com Microsoft.\n" + msg
        raise AppError(msg[-3500:] or "O Azure CLI retornou um erro.")
    try:
        parsed = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError as exc:
        command_finished(log_id, "error", "Resposta JSON inválida", started_at, proc.stdout)
        raise AppError("Resposta inesperada do Azure CLI: " + proc.stdout[:500]) from exc
    response = json.dumps(parsed, ensure_ascii=False, indent=2) if proc.stdout.strip() else ""
    command_finished(log_id, "success", f"Concluído com código {proc.returncode}", started_at, response)
    return parsed
