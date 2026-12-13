"""Local HTTP API and application lifecycle."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .boards import (
    connection_status, create_sprint, create_sprint_duplicates, duplicate_iterations,
    duplicate_sprint_items, sprint_capacity, sprint_window, update_sprint_dates,
)
from .commands import (
    COMMAND_LOG, COMMAND_LOG_LOCK, az_available, close_persistent_log, command_finished,
    prune_persistent_logs,
    command_started, run_az,
)
from .config import ROOT, AppError, load_config, save_config
from .holidays import HolidayApiError, holidays_for_period

AUTH_LOCK = threading.Lock()
AUTH_STATE = {"running": False, "output": "", "success": None}


def backend_build_id():
    digest = hashlib.sha256()
    for source in sorted([ROOT / "app.py", *Path(__file__).resolve().parent.glob("*.py")]):
        digest.update(source.name.encode())
        digest.update(source.read_bytes())
    return digest.hexdigest()


def public_config(config):
    public = dict(config)
    public["feriados_api_configured"] = bool(public.pop("feriados_api_token", ""))
    return public


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # The browser can leave while a real Azure CLI request is finishing.
            # The client is gone, so there is no response to send in that case.
            pass

    def body_json(self):
        size = int(self.headers.get("Content-Length", "0"))
        if size > 1_000_000:
            raise AppError("Requisição excede o tamanho permitido.")
        return json.loads(self.rfile.read(size) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/commands":
            show_sensitive = parse_qs(urlparse(self.path).query).get("show_sensitive") == ["1"]
            with COMMAND_LOG_LOCK:
                entries = [dict(entry) for entry in COMMAND_LOG]
            for entry in entries:
                entry["has_response"] = bool(entry.get("_response"))
                if show_sensitive:
                    entry["command"] = entry["_sensitive_command"]
                    if entry.get("_response"):
                        entry["response"] = entry["_response"]
                entry.pop("_sensitive_command", None)
                entry.pop("_response", None)
            self.send_json({"commands": entries})
        elif path == "/api/status":
            with AUTH_LOCK:
                auth = AUTH_STATE.copy()
            self.send_json({"az_available": az_available(), "config": public_config(load_config()), "auth": auth})
        elif path == "/api/version":
            try:
                frontend = hashlib.sha256((ROOT / "index.html").read_bytes()).hexdigest()
            except OSError:
                frontend = "unavailable"
            self.send_json({"server": backend_build_id(), "frontend": frontend})
        elif path == "/":
            try:
                body = (ROOT / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                self.send_error(404)
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            data = self.body_json()
            path = urlparse(self.path).path
            if path == "/api/commands/clear":
                with COMMAND_LOG_LOCK:
                    COMMAND_LOG.clear()
                self.send_json({"cleared": True})
            elif path == "/api/config":
                self.send_json({"config": public_config(save_config(data))})
            elif path == "/api/connection":
                self.send_json(connection_status(data))
            elif path == "/api/login":
                save_config(data)
                args = ["login", "--allow-no-subscriptions"]
                if not az_available():
                    raise AppError("Azure CLI não encontrado. Instale o Azure CLI e reinicie a aplicação.")
                with AUTH_LOCK:
                    if AUTH_STATE["running"]:
                        raise AppError("Já existe um login em andamento.")
                    AUTH_STATE.update({"running": True, "output": "Iniciando login...", "success": None})
                threading.Thread(target=run_login, args=(args,), daemon=True).start()
                self.send_json({"message": "Login iniciado."})
            elif path == "/api/sprints":
                config = save_config(data)
                older = int(data.get("older", 3))
                newer = int(data.get("newer", 3))
                self.send_json(sprint_window(config, older, newer))
            elif path == "/api/sprint-dates":
                config = save_config(data)
                result = update_sprint_dates(
                    config,
                    data.get("iteration_id"),
                    data.get("start"),
                    data.get("finish"),
                )
                self.send_json({"iteration": result})
            elif path == "/api/sprints/create":
                config = save_config(data)
                result = create_sprint(
                    config,
                    data.get("name"),
                    data.get("start"),
                    data.get("finish"),
                    data.get("team_days_off"),
                )
                self.send_json({"sprint": result})
            elif path == "/api/sprint-capacity":
                config = save_config(data)
                self.send_json(sprint_capacity(config, data.get("iteration_id")))
            elif path == "/api/sprints/holidays":
                self.send_json({"holidays": holidays_for_period(load_config(), data.get("start"), data.get("finish"))})
            elif path == "/api/duplicate/iterations":
                config = save_config(data)
                self.send_json({"iterations": duplicate_iterations(config)})
            elif path == "/api/duplicate/items":
                config = save_config(data)
                self.send_json(duplicate_sprint_items(config, data.get("origin_iteration_id")))
            elif path == "/api/duplicate/create":
                config = save_config(data)
                access = connection_status(config)
                if access.get("state") != "connected":
                    raise AppError("Valide a conexão com o Azure Boards antes de criar work items.")
                result = create_sprint_duplicates(
                    config,
                    data.get("origin_iteration_id"),
                    data.get("destination_iteration_id"),
                    data.get("work_item_ids"),
                )
                self.send_json(result)
            else:
                self.send_error(404)
        except HolidayApiError as exc:
            self.send_json({"error": str(exc), "retryable": exc.retryable}, 400)
        except AppError as exc:
            self.send_json({"error": str(exc)}, 400)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.send_json({"error": f"Dados inválidos: {exc}"}, 400)
        except Exception as exc:  # Keep unexpected failures visible in the UI.
            self.send_json({"error": f"Erro inesperado: {exc}"}, 500)

    def log_message(self, fmt, *args):
        print("[http] " + fmt % args)


def main():
    prune_persistent_logs()
    port = int(os.environ.get("AZURE_PLANNER_PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"Azure Sprint Planner disponível em {url} (Ctrl+C para encerrar)")
    threading.Thread(target=watch_server_source, daemon=True).start()
    if os.environ.get("AZURE_PLANNER_NO_BROWSER") != "1":
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando aplicação.")
    finally:
        server.server_close()
        close_persistent_log()


def watch_server_source():
    sources = [ROOT / "app.py", *Path(__file__).resolve().parent.glob("*.py")]

    def signature():
        try:
            return tuple((source, source.stat().st_mtime_ns, source.stat().st_size) for source in sources)
        except OSError:
            return ()

    observed = signature()
    changed_signature = None
    changed_at = None
    while True:
        time.sleep(0.5)
        current = signature()
        if not current:
            continue
        if current == observed:
            changed_signature = None
            changed_at = None
            continue
        if current != changed_signature:
            changed_signature = current
            changed_at = time.monotonic()
            continue
        if time.monotonic() - changed_at >= 1:
            try:
                for source in sources:
                    compile(source.read_bytes(), str(source), "exec")
            except (OSError, SyntaxError) as exc:
                line = f" na linha {exc.lineno}" if isinstance(exc, SyntaxError) and exc.lineno else ""
                print(f"app.py ainda não pode ser recarregado{line}; aguardando outra alteração.", flush=True)
                observed = current
                changed_signature = None
                changed_at = None
                continue
            print("app.py alterado; reiniciando o servidor para aplicar as mudanças.", flush=True)
            os.execv(sys.executable, [sys.executable, *sys.argv])


def run_login(args):
    started_at = datetime.now().timestamp()
    log_id = command_started(args)
    try:
        proc = subprocess.Popen(["az", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        lines = []
        for line in proc.stdout:
            lines.append(line.rstrip())
            with AUTH_LOCK:
                AUTH_STATE["output"] = "\n".join(lines)[-8000:]
        code = proc.wait(timeout=300)
        command_finished(
            log_id, "success" if code == 0 else "error",
            f"Finalizado com código {code}", started_at,
            response="\n".join(lines), exit_code=code,
        )
        with AUTH_LOCK:
            AUTH_STATE.update({"running": False, "success": code == 0, "output": "\n".join(lines)[-8000:] or ("Login concluído." if code == 0 else "Falha no login Azure.")})
    except Exception as exc:
        command_finished(log_id, "error", f"Falha: {type(exc).__name__}", started_at, response=str(exc))
        with AUTH_LOCK:
            AUTH_STATE.update({"running": False, "success": False, "output": str(exc)})




if __name__ == "__main__":
    main()
