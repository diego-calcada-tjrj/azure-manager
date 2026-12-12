"""Azure Boards queries and work item operations."""

from __future__ import annotations

import re
from datetime import date, datetime

from .config import AppError
from .commands import az_available, run_az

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
