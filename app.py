#!/usr/bin/env python3
"""Local Azure Boards Sprint planner. Uses only Python's standard library."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import webbrowser
from collections import defaultdict
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
CONFIG_FILE = Path(os.environ.get("AZURE_PLANNER_CONFIG_FILE", ROOT / "config.json"))
SERVER_BUILD_ID = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
DEFAULT_CONFIG = {
    "organization": "",
    "project": "",
    "team": "",
    "area": "eproc\\eproc\\DIDEP",
    "pbi_type": "Product Backlog Item",
    "task_type": "Task",
    "history_sprints": 3,
    "recurrence_threshold": 2,
    "early_sprint_days": 3,
}
CONFIG_LOCK = threading.Lock()
AUTH_LOCK = threading.Lock()
AUTH_STATE = {"running": False, "output": "", "success": None}
COMMAND_LOG_LOCK = threading.Lock()
COMMAND_LOG = []
COMMAND_LOG_LIMIT = 200
COMMAND_RESPONSE_LIMIT = 100_000
COMMAND_LOG_ID = 0


class AppError(Exception):
    pass


def load_config():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return {**DEFAULT_CONFIG, **data}
    except (OSError, ValueError):
        return DEFAULT_CONFIG.copy()


def save_config(data):
    clean = {key: data.get(key, DEFAULT_CONFIG[key]) for key in DEFAULT_CONFIG}
    clean["history_sprints"] = max(1, min(12, int(clean["history_sprints"])))
    clean["recurrence_threshold"] = max(1, min(clean["history_sprints"], int(clean["recurrence_threshold"])))
    clean["early_sprint_days"] = max(0, min(30, int(clean["early_sprint_days"])))
    with CONFIG_LOCK:
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    return clean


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


def connection_status(config):
    if not az_available():
        return {"state": "cli_missing", "detail": "Instale o Azure CLI neste ambiente para acessar o Azure Boards."}
    if not config.get("organization") or not config.get("project") or not config.get("team"):
        return {"state": "configure", "detail": "Informe organização, projeto e equipe em Configurações."}
    try:
        run_az(["boards", "iteration", "team", "list", "--team", config["team"], *context_args(config)], timeout=120)
        try:
            user_name = run_az(["account", "show", "--query", "user.name", "--output", "json"])
        except AppError:
            user_name = ""
        return {
            "state": "connected",
            "detail": f"Acesso confirmado · {config['project']} / {config['team']}",
            "user_name": user_name.strip() if isinstance(user_name, str) else "",
        }
    except AppError as exc:
        message = str(exc)
        lower = message.lower()
        if "53003" in message:
            return {"state": "login_blocked", "detail": "A organização bloqueou este login por política de acesso. Consulte o suporte de TI."}
        if any(token in lower for token in ("az login", "not logged", "authentication", "sessão do azure cli", "please run")):
            return {"state": "login_required", "detail": "Entre com sua conta Microsoft para consultar o Azure Boards."}
        if "401" in lower:
            return {"state": "login_required", "detail": "A sessão parece expirada. Entre novamente com sua conta Microsoft."}
        if any(token in lower for token in ("403", "tf400813", "not authorized", "access denied", "permission")):
            return {"state": "permission_denied", "detail": "A conta está autenticada, mas não conseguiu acessar a equipe ou o projeto configurado."}
        return {"state": "error", "detail": message[:500] or "Não foi possível validar o acesso ao Azure Boards."}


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


def context_args(config):
    args = ["--org", config["organization"], "--project", config["project"], "--output", "json"]
    return args


def parse_day(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except (TypeError, ValueError):
        return None


def flatten_items(raw):
    if isinstance(raw, list):
        values = raw
    elif isinstance(raw, dict):
        values = raw.get("workItems", raw.get("value", raw.get("items", [])))
    else:
        values = []
    result = []
    for item in values:
        if not isinstance(item, dict):
            continue
        fields = item.get("fields", item)
        assigned = fields.get("System.AssignedTo", fields.get("assignedTo", ""))
        assigned_identity = ""
        if isinstance(assigned, dict):
            assigned_identity = assigned.get("uniqueName") or assigned.get("mailAddress") or ""
            assigned = assigned.get("displayName") or assigned.get("uniqueName") or ""
        elif isinstance(assigned, str) and "@" in assigned:
            assigned_identity = assigned
        result.append({
            "id": item.get("id", fields.get("System.Id", fields.get("id"))),
            "title": fields.get("System.Title", fields.get("title", "")),
            "type": fields.get("System.WorkItemType", fields.get("workItemType", "")),
            "iteration": fields.get("System.IterationPath", fields.get("iterationPath", "")),
            "area": fields.get("System.AreaPath", fields.get("areaPath", "")),
            "parent": fields.get("System.Parent", fields.get("parent")),
            "state": fields.get("System.State", fields.get("state", "")),
            "assigned_to": assigned,
            "assigned_identity": assigned_identity,
            "description": fields.get("System.Description", fields.get("description", "")),
            "tags": fields.get("System.Tags", fields.get("tags", "")),
        })
    return result


def normalized_title(title):
    text = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", text)).strip()


def team_iterations(config):
    org, project, team = config["organization"], config["project"], config["team"]
    if not org or not project or not team:
        raise AppError("Preencha organização, projeto e equipe nas Configurações antes de consultar os dados.")
    raw = run_az(["boards", "iteration", "team", "list", "--team", team, *context_args(config)])
    iterations = raw if isinstance(raw, list) else raw.get("value", []) if isinstance(raw, dict) else []
    parsed = []
    for item in iterations:
        attributes = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
        start = parse_day(attributes.get("startDate") or item.get("startDate") or item.get("start_date"))
        finish = parse_day(attributes.get("finishDate") or item.get("finishDate") or item.get("finish_date"))
        if not item.get("path") or not start:
            continue
        timeframe = attributes.get("timeFrame") or item.get("timeFrame") or ""
        parsed.append({**item, "timeFrame": timeframe, "start": start, "finish": finish, "path": item["path"]})
    parsed.sort(key=lambda it: it["start"])
    today = date.today()
    current = next((it for it in parsed if str(it.get("timeFrame", "")).lower() == "current"), None)
    if current is None:
        in_range = [it for it in parsed if it["start"] <= today and (not it["finish"] or today <= it["finish"])]
        current = max(in_range, key=lambda it: it["start"], default=None)
    if current is None:
        raise AppError("Não foi possível identificar a Sprint corrente da equipe. Verifique as iterações e suas datas no Azure Boards.")
    return parsed, current


def sprint_view(item):
    return {"name": item.get("name") or item["path"].split("\\")[-1], "path": item["path"], "start": item["start"].isoformat(), "finish": item["finish"].isoformat() if item["finish"] else None}


def sprint_window(config, older=3, newer=3):
    iterations, current = team_iterations(config)
    current_index = next(i for i, item in enumerate(iterations) if item["path"] == current["path"])
    older_count = current_index if older == -1 else min(max(0, older), current_index)
    newer_available = len(iterations) - current_index - 1
    newer_count = newer_available if newer == -1 else min(max(0, newer), newer_available)
    start = current_index - older_count
    end = current_index + newer_count + 1
    rows = []
    for index, item in enumerate(iterations[start:end], start):
        position = "current" if index == current_index else "past" if index < current_index else "future"
        rows.append({**sprint_view(item), "id": item.get("id"), "position": position})
    return {
        "sprints": rows,
        "current_path": current["path"],
        "has_older": start > 0,
        "has_newer": end < len(iterations),
        "total": len(iterations),
    }


def sprint_capacity(config, iteration_id):
    if not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", str(iteration_id or "")):
        raise AppError("Identificador de Sprint inválido.")
    iterations, _ = team_iterations(config)
    if not any(str(item.get("id", "")).lower() == iteration_id.lower() for item in iterations):
        raise AppError("A Sprint informada não pertence à equipe configurada.")

    route = ["--route-parameters", f"project={config['project']}", f"team={config['team']}", f"iterationId={iteration_id}"]
    def get_work_resource(resource):
        invoke_context = ["--org", config["organization"], "--output", "json"]
        return run_az(["devops", "invoke", "--area", "work", "--resource", resource, *route, "--api-version", "7.1", *invoke_context]) or {}

    capacity = get_work_resource("capacities")
    days_off = get_work_resource("teamdaysoff")
    members = capacity.get("teamMembers", []) if isinstance(capacity, dict) else []
    return {
        "total_capacity_per_day": capacity.get("totalCapacityPerDay", 0),
        "total_individual_days_off": capacity.get("totalDaysOff", 0),
        "members_with_capacity": len(members),
        "team_days_off": days_off.get("daysOff", []) if isinstance(days_off, dict) else [],
    }


def current_sprint_items(config):
    _, current = team_iterations(config)
    wiql = make_wiql(config, [current["path"]])
    raw = run_az(["boards", "query", "--wiql", wiql, *context_args(config)])
    items = [item for item in flatten_items(raw) if item["title"]]
    mine_wiql = make_wiql(config, [current["path"]], assigned_to_me=True)
    mine_raw = run_az(["boards", "query", "--wiql", mine_wiql, *context_args(config)])
    my_item_ids = {str(item["id"]) for item in flatten_items(mine_raw) if item["id"] is not None}
    for item in items:
        item.pop("assigned_identity", None)
        item["assigned_to_me"] = item["id"] is not None and str(item["id"]) in my_item_ids
    items.sort(key=lambda item: (item["type"] == config["task_type"], item["type"].casefold(), item["title"].casefold()))
    return {"sprint": sprint_view(current), "items": items, "can_filter_my_items": True}


def duplicate_iterations(config):
    iterations, current = team_iterations(config)
    result = []
    for item in iterations:
        entry = sprint_view(item)
        entry.update({"id": str(item.get("id") or ""), "position": "current" if item["path"] == current["path"] else ""})
        result.append(entry)
    return result


def duplicate_sprint_items(config, iteration_id):
    iterations, _ = team_iterations(config)
    source = next((item for item in iterations if str(item.get("id") or "") == str(iteration_id)), None)
    if source is None:
        raise AppError("A Sprint de origem não pertence à equipe configurada.")
    path = source["path"].replace("'", "''")
    area = config["area"].replace("'", "''")
    pbi_type = config["pbi_type"].replace("'", "''")
    task_type = config["task_type"].replace("'", "''")
    wiql = (
        "SELECT [System.Id], [System.Title], [System.WorkItemType], [System.IterationPath], "
        "[System.AreaPath], [System.Parent], [System.State], [System.AssignedTo], [System.Description], "
        "[System.Tags] FROM WorkItems WHERE "
        f"[System.AreaPath] UNDER '{area}' AND [System.IterationPath] = '{path}' "
        f"AND [System.WorkItemType] IN ('{pbi_type}', '{task_type}')"
    )
    raw = run_az(["boards", "query", "--wiql", wiql, *context_args(config)])
    items = [item for item in flatten_items(raw) if item["title"]]
    mine_wiql = make_wiql(config, [source["path"]], assigned_to_me=True)
    mine_raw = run_az(["boards", "query", "--wiql", mine_wiql, *context_args(config)])
    mine_ids = {str(item["id"]) for item in flatten_items(mine_raw) if item["id"] is not None}
    for item in items:
        item["assigned_to_me"] = item["id"] is not None and str(item["id"]) in mine_ids
    items.sort(key=lambda item: (item["type"].casefold() == config["task_type"].casefold(), item["type"].casefold(), item["title"].casefold()))
    return {"origin": sprint_view(source), "items": items}


def create_sprint_duplicates(config, origin_id, destination_id, selected_ids):
    if not isinstance(selected_ids, list) or not selected_ids:
        raise AppError("Selecione pelo menos um work item para criar a cópia.")
    if len(selected_ids) > 1000:
        raise AppError("Selecione no máximo 1000 work items por operação.")
    selected_ids = list(dict.fromkeys(str(item_id) for item_id in selected_ids))
    if any(not re.fullmatch(r"[1-9][0-9]*", item_id) for item_id in selected_ids):
        raise AppError("A seleção contém um identificador de work item inválido.")

    iterations, _ = team_iterations(config)
    source = next((item for item in iterations if str(item.get("id") or "") == str(origin_id)), None)
    destination = next((item for item in iterations if str(item.get("id") or "") == str(destination_id)), None)
    if source is None or destination is None:
        raise AppError("As Sprints de origem e destino devem pertencer à equipe configurada.")
    if source["path"] == destination["path"]:
        raise AppError("Escolha Sprints diferentes para origem e destino.")

    available = duplicate_sprint_items(config, origin_id)["items"]
    available_by_id = {str(item["id"]): item for item in available if item["id"] is not None}
    missing = [item_id for item_id in selected_ids if item_id not in available_by_id]
    if missing:
        raise AppError("Um ou mais work items selecionados não pertencem mais à Sprint de origem. Atualize a lista e tente novamente.")

    selected = [available_by_id[item_id] for item_id in selected_ids]
    selected.sort(key=lambda item: (item["type"].casefold() == config["task_type"].casefold(), item["type"].casefold(), item["title"].casefold()))
    created = []
    new_id_by_source_id = {}
    try:
        for item in selected:
            args = [
                "boards", "work-item", "create",
                "--title", item["title"],
                "--type", item["type"],
                "--area", item["area"] or config["area"],
                "--iteration", destination["path"],
                *context_args(config),
            ]
            if item["assigned_identity"]:
                args.extend(["--assigned-to", item["assigned_identity"]])
            if item["description"]:
                args.extend(["--description", item["description"]])
            fields = []
            if item["tags"]:
                fields.append(f"System.Tags={item['tags']}")
            if fields:
                args.extend(["--fields", *fields])

            result = run_az(args)
            new_id = result.get("id") if isinstance(result, dict) else None
            if not new_id:
                raise AppError(f"O Azure Boards não retornou o ID criado para o work item #{item['id']}.")
            created_item = {"source_id": item["id"], "id": new_id, "type": item["type"], "title": item["title"]}
            created.append(created_item)
            new_id_by_source_id[str(item["id"])] = str(new_id)

            if item["type"].casefold() == config["task_type"].casefold() and item["parent"] is not None:
                parent_id = new_id_by_source_id.get(str(item["parent"]), str(item["parent"]))
                run_az([
                    "boards", "work-item", "relation", "add",
                    "--id", str(new_id), "--relation-type", "parent", "--target-id", parent_id,
                    "--org", config["organization"], "--output", "json",
                ])
    except Exception as exc:
        return {"complete": False, "created": created, "error": str(exc)}

    return {"complete": True, "created": created, "destination": sprint_view(destination)}


def sprint_plan(config, target_iteration_id=None):
    parsed, current = team_iterations(config)
    if target_iteration_id:
        target = next((it for it in parsed if str(it.get("id", "")) == str(target_iteration_id)), None)
        if target is None:
            raise AppError("A Sprint selecionada não pertence à equipe configurada.")
        rule = "Sprint selecionada manualmente."
    else:
        today = date.today()
        age_days = (today - current["start"]).days
        if 0 <= age_days < int(config["early_sprint_days"]):
            target = current
            rule = f"Sprint corrente: começou há {age_days} dia(s), dentro do limite de {config['early_sprint_days']} dias."
        else:
            target = next((it for it in parsed if it["start"] > current["start"]), None)
            if not target:
                raise AppError("Não há Sprint seguinte cadastrada para esta equipe.")
            rule = f"Sprint seguinte: a Sprint corrente começou há {age_days} dia(s), fora do limite de {config['early_sprint_days']} dias."

    history_limit = int(config["history_sprints"])
    historical = [it for it in parsed if it["start"] < target["start"]][-history_limit:]
    if len(historical) < history_limit:
        raise AppError(f"Foram encontradas apenas {len(historical)} Sprint(s) anterior(es); são necessárias {history_limit}.")

    choices = []
    for index, iteration in enumerate(parsed):
        choice = sprint_view(iteration)
        choice.update({
            "id": str(iteration.get("id") or ""),
            "selectable": bool(iteration.get("id")) and index >= history_limit,
        })
        choices.append(choice)

    target_view = sprint_view(target)
    target_view["id"] = str(target.get("id") or "")
    return {
        "target": target_view,
        "history": [sprint_view(it) for it in historical],
        "choices": choices,
        "rule": rule,
    }


def make_wiql(config, paths, assigned_to_me=False):
    def lit(value):
        return "'" + value.replace("'", "''") + "'"
    iteration = ", ".join(lit(path) for path in paths)
    area = config["area"].replace("'", "''")
    assigned_filter = " AND [System.AssignedTo] = @Me" if assigned_to_me else ""
    return ("SELECT [System.Id], [System.Title], [System.WorkItemType], [System.IterationPath], "
            "[System.AreaPath], [System.Parent], [System.State], [System.AssignedTo] FROM WorkItems WHERE "
            f"[System.AreaPath] UNDER '{area}' AND [System.IterationPath] IN ({iteration}) "
            "AND [System.WorkItemType] <> ''" + assigned_filter)


def build_candidates(config, plan):
    wiql = make_wiql(config, [it["path"] for it in plan["history"]], assigned_to_me=True)
    raw = run_az(["boards", "query", "--wiql", wiql, *context_args(config)])
    items = flatten_items(raw)
    history_by_path = {it["path"]: it["name"] for it in plan["history"]}
    history_position = {it["path"]: index for index, it in enumerate(plan["history"])}
    selected_paths = set(history_by_path)
    items = [item for item in items if item["iteration"] in selected_paths and item["title"]]
    target_raw = run_az(["boards", "query", "--wiql", make_wiql(config, [plan["target"]["path"]]), *context_args(config)])
    target_items = [item for item in flatten_items(target_raw) if item["title"]]
    existing_pbis = {normalized_title(item["title"]) for item in target_items if item["type"] == config["pbi_type"]}
    target_parent_by_id = {str(item["id"]): item for item in target_items if item["type"] == config["pbi_type"] and item["id"] is not None}
    existing_tasks = set()
    for item in target_items:
        if item["type"] != config["task_type"]:
            continue
        parent = target_parent_by_id.get(str(item["parent"]))
        if parent:
            existing_tasks.add((normalized_title(parent["title"]), normalized_title(item["title"])))
    parents_by_id = {str(it["id"]): it for it in items if it["type"] == config["pbi_type"] and it["id"] is not None}

    pbi_sprints = defaultdict(set)
    pbi_titles = {}
    latest_pbi_by_title = {}
    task_sprints = defaultdict(set)
    task_titles = {}
    task_parent_keys = {}
    for source_order, item in enumerate(items):
        key = normalized_title(item["title"])
        sprint = item["iteration"]
        if item["type"] == config["pbi_type"]:
            pbi_sprints[key].add(sprint)
            pbi_titles.setdefault(key, item["title"])
            try:
                item_id = int(item["id"])
            except (TypeError, ValueError):
                item_id = -1
            rank = (history_position.get(sprint, -1), item_id, source_order)
            previous = latest_pbi_by_title.get(key)
            if previous is None or rank > previous[0]:
                latest_pbi_by_title[key] = (rank, item)
        elif item["type"] == config["task_type"]:
            parent = parents_by_id.get(str(item["parent"]))
            parent_key = normalized_title(parent["title"]) if parent else ""
            if not parent_key:
                continue
            task_key = (parent_key, key)
            task_sprints[task_key].add(sprint)
            task_titles.setdefault(task_key, item["title"])
            task_parent_keys[task_key] = parent_key

    threshold = int(config["recurrence_threshold"])
    qualifying_pbis = {key for key, sprints in pbi_sprints.items() if len(sprints) >= threshold}
    candidates = []
    for key in sorted(qualifying_pbis, key=lambda k: pbi_titles[k].casefold()):
        if key in existing_pbis:
            continue
        latest_pbi = latest_pbi_by_title[key][1]
        candidates.append({
            "key": "pbi:" + key,
            "kind": "pbi",
            "title": pbi_titles[key],
            "type": config["pbi_type"],
            "occurrences": len(pbi_sprints[key]),
            "history_count": len(plan["history"]),
            "last_pbi_sprint": history_by_path[latest_pbi["iteration"]],
            "last_assigned_to": latest_pbi["assigned_to"] or "Não atribuído",
            "children": [],
        })
        parent = candidates[-1]
        for (parent_key, task_key), sprints in sorted(task_sprints.items(), key=lambda pair: task_titles[pair[0]].casefold()):
            if parent_key == key and len(sprints) >= threshold and (parent_key, task_key) not in existing_tasks:
                parent["children"].append({"key": "task:" + parent_key + ":" + task_key, "kind": "task", "title": task_titles[(parent_key, task_key)], "type": config["task_type"], "occurrences": len(sprints), "history_count": len(plan["history"])})
    return candidates, len(items)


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
            self.send_json({"az_available": az_available(), "config": load_config(), "auth": auth})
        elif path == "/api/version":
            try:
                frontend = hashlib.sha256((ROOT / "index.html").read_bytes()).hexdigest()
            except OSError:
                frontend = "unavailable"
            self.send_json({"server": SERVER_BUILD_ID, "frontend": frontend})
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
                self.send_json({"config": save_config(data)})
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
            elif path == "/api/plan":
                config = save_config(data)
                plan = sprint_plan(config, data.get("target_iteration_id"))
                candidates, item_count = build_candidates(config, plan)
                self.send_json({"plan": plan, "candidates": candidates, "items_scanned": item_count, "config": config})
            elif path == "/api/current":
                config = save_config(data)
                self.send_json({**current_sprint_items(config), "area": config["area"]})
            elif path == "/api/sprints":
                config = save_config(data)
                older = int(data.get("older", 3))
                newer = int(data.get("newer", 3))
                self.send_json(sprint_window(config, older, newer))
            elif path == "/api/sprint-capacity":
                config = save_config(data)
                self.send_json(sprint_capacity(config, data.get("iteration_id")))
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
        except AppError as exc:
            self.send_json({"error": str(exc)}, 400)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.send_json({"error": f"Dados inválidos: {exc}"}, 400)
        except Exception as exc:  # Keep unexpected failures visible in the UI.
            self.send_json({"error": f"Erro inesperado: {exc}"}, 500)

    def log_message(self, fmt, *args):
        print("[http] " + fmt % args)


def main():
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


def watch_server_source():
    source = Path(__file__)
    try:
        observed = (source.stat().st_mtime_ns, source.stat().st_size)
    except OSError:
        return
    changed_signature = None
    changed_at = None
    while True:
        time.sleep(0.5)
        try:
            current = (source.stat().st_mtime_ns, source.stat().st_size)
        except OSError:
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
        command_finished(log_id, "success" if code == 0 else "error", f"Finalizado com código {code}", started_at)
        with AUTH_LOCK:
            AUTH_STATE.update({"running": False, "success": code == 0, "output": "\n".join(lines)[-8000:] or ("Login concluído." if code == 0 else "Falha no login Azure.")})
    except Exception as exc:
        command_finished(log_id, "error", f"Falha: {type(exc).__name__}", started_at)
        with AUTH_LOCK:
            AUTH_STATE.update({"running": False, "success": False, "output": str(exc)})


if __name__ == "__main__":
    main()
