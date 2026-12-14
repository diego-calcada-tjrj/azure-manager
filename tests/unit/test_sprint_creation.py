import unittest
from datetime import date
import json
from pathlib import Path
from unittest.mock import call, patch

from azure_planner import boards
from azure_planner.config import AppError


CONFIG = {
    "organization": "https://dev.azure.com/example",
    "project": "Example",
    "team": "Team",
}
LAST_SPRINT = {
    "id": "last-sprint",
    "path": "\\Example\\Iteration\\Release 1\\Sprint 27 - Janeiro",
    "name": "Sprint 27 - Janeiro",
    "start": date(2027, 1, 1),
    "finish": date(2027, 1, 29),
}


def project_iteration_tree(include_new_sprint=False):
    children = [{
        "id": "last-sprint",
        "path": "Example\\Iteration\\Release 1\\Sprint 27 - Janeiro",
        "name": "Sprint 27 - Janeiro",
    }]
    if include_new_sprint:
        children.append({
            "identifier": "new-sprint-id",
            "path": "Example\\Iteration\\Release 1\\27 - Fevereiro",
            "attributes": {"startDate": "2027-02-01T00:00:00Z", "finishDate": "2027-02-28T00:00:00Z"},
        })
    return {"path": "Example", "children": [{
        "path": "Example\\Iteration",
        "children": [{"path": "Example\\Iteration\\Release 1", "children": children}],
    }]}


class SprintCreationTests(unittest.TestCase):
    def test_normalizes_relative_team_iteration_path_before_cli_create(self):
        relative_latest = {**LAST_SPRINT, "path": "Example\\Iteration\\Release 1\\Sprint 27 - Janeiro"}
        with patch.object(boards, "team_iterations", return_value=([relative_latest], relative_latest)), patch.object(
            boards, "run_az", side_effect=[project_iteration_tree(), {"identifier": "new-sprint-id"}, {"id": "new-sprint-id"}]
        ) as run_az:
            boards.create_sprint(CONFIG, "27 - Fevereiro", "2027-02-01", "2027-02-28")

        list_args = run_az.call_args_list[0].args[0]
        self.assertEqual(list_args[:4], ["boards", "iteration", "project", "list"])
        self.assertNotIn("--path", list_args)
        create_args = run_az.call_args_list[1].args[0]
        self.assertEqual(create_args[create_args.index("--path") + 1], "Example\\Iteration\\Release 1")

    def test_matches_team_path_without_iteration_root_to_project_tree(self):
        config = {**CONFIG, "project": "eproc"}
        team_latest = {**LAST_SPRINT, "path": "eproc\\DIDEP\\27 - Janeiro"}
        project_tree = {
            "path": "\\eproc\\Iteration",
            "children": [{
                "path": "\\eproc\\Iteration\\DIDEP",
                "children": [{"path": "\\eproc\\Iteration\\DIDEP\\27 - Janeiro"}],
            }],
        }
        with patch.object(boards, "team_iterations", return_value=([team_latest], team_latest)), patch.object(
            boards, "run_az", side_effect=[project_tree, {"identifier": "new-sprint-id"}, {"id": "new-sprint-id"}]
        ) as run_az:
            boards.create_sprint(config, "27 - Fevereiro", "2027-02-01", "2027-02-28")

        create_args = run_az.call_args_list[1].args[0]
        self.assertEqual(
            create_args[create_args.index("--path") + 1],
            "\\eproc\\Iteration\\DIDEP",
        )

    def test_creates_project_iteration_then_adds_it_to_the_team(self):
        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT], LAST_SPRINT)), patch.object(
            boards, "run_az", side_effect=[project_iteration_tree(), {"identifier": "new-sprint-id"}, {"id": "new-sprint-id"}]
        ) as run_az:
            sprint = boards.create_sprint(CONFIG, "27 - Fevereiro", "2027-02-01", "2027-02-28")

        self.assertEqual(sprint, {
            "id": "new-sprint-id",
            "name": "27 - Fevereiro",
            "path": "Example\\Iteration\\Release 1\\27 - Fevereiro",
            "start": "2027-02-01",
            "finish": "2027-02-28",
        })
        self.assertEqual(run_az.call_args_list, [
            call([
                "boards", "iteration", "project", "list",
                "--depth", "50",
                "--org", CONFIG["organization"], "--project", CONFIG["project"], "--output", "json",
            ]),
            call([
                "boards", "iteration", "project", "create",
                "--name", "27 - Fevereiro",
                "--path", "Example\\Iteration\\Release 1",
                "--start-date", "2027-02-01",
                "--finish-date", "2027-02-28",
                "--org", CONFIG["organization"], "--project", CONFIG["project"], "--output", "json",
            ]),
            call([
                "boards", "iteration", "team", "add",
                "--id", "new-sprint-id", "--team", CONFIG["team"],
                "--org", CONFIG["organization"], "--project", CONFIG["project"], "--output", "json",
            ]),
        ])

    def test_saves_selected_days_off_after_adding_the_sprint_to_the_team(self):
        calls = []

        def run_az_side_effect(args, **kwargs):
            calls.append(args)
            if args[:4] == ["boards", "iteration", "project", "list"]:
                return project_iteration_tree()
            if args[:4] == ["boards", "iteration", "project", "create"]:
                return {"identifier": "new-sprint-id"}
            if args[:4] == ["boards", "iteration", "team", "add"]:
                return {"id": "new-sprint-id"}
            payload_path = args[args.index("--in-file") + 1]
            body = json.loads(Path(payload_path).read_text(encoding="utf-8"))
            self.assertEqual(body, {"daysOff": [
                {"start": "2027-02-08T00:00:00Z", "end": "2027-02-08T00:00:00Z"},
                {"start": "2027-02-12T00:00:00Z", "end": "2027-02-12T00:00:00Z"},
            ]})
            return {"daysOff": body["daysOff"]}

        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT], LAST_SPRINT)), patch.object(
            boards, "run_az", side_effect=run_az_side_effect
        ):
            boards.create_sprint(
                CONFIG, "27 - Fevereiro", "2027-02-01", "2027-02-28",
                ["2027-02-12", "2027-02-08", "2027-02-12"],
            )

        self.assertEqual(calls[-1][:6], [
            "devops", "invoke", "--area", "work", "--resource", "teamdaysoff",
        ])

    def test_reuses_existing_project_iteration_after_a_partial_previous_attempt(self):
        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT], LAST_SPRINT)), patch.object(
            boards, "run_az", side_effect=[project_iteration_tree(include_new_sprint=True), {"id": "new-sprint-id"}]
        ) as run_az:
            sprint = boards.create_sprint(CONFIG, "27 - Fevereiro", "2027-02-01", "2027-02-28")

        self.assertEqual(sprint["id"], "new-sprint-id")
        self.assertEqual(run_az.call_count, 2)
        self.assertEqual(run_az.call_args_list[1].args[0][:4], [
            "boards", "iteration", "team", "add",
        ])

    def test_returns_existing_team_sprint_after_a_lost_success_response(self):
        created = {
            **LAST_SPRINT,
            "id": "new-sprint-id",
            "name": "27 - Fevereiro",
            "path": "\\Example\\Iteration\\Release 1\\27 - Fevereiro",
            "start": date(2027, 2, 1),
            "finish": date(2027, 2, 28),
        }
        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT, created], LAST_SPRINT)), patch.object(
            boards, "run_az"
        ) as run_az:
            sprint = boards.create_sprint(CONFIG, "27 - Fevereiro", "2027-02-01", "2027-02-28")

        self.assertEqual(sprint["id"], "new-sprint-id")
        run_az.assert_not_called()

    def test_rejects_dates_that_overlap_the_last_sprint(self):
        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT], LAST_SPRINT)), patch.object(
            boards, "run_az"
        ) as run_az:
            with self.assertRaises(AppError):
                boards.create_sprint(CONFIG, "Sprint 28", "2027-01-29", "2027-02-25")

        run_az.assert_not_called()

    def test_reports_when_creation_succeeded_but_team_assignment_failed(self):
        with patch.object(boards, "team_iterations", return_value=([LAST_SPRINT], LAST_SPRINT)), patch.object(
            boards,
            "run_az",
            side_effect=[project_iteration_tree(), {"identifier": "new-sprint-id"}, AppError("Permissão negada")],
        ):
            with self.assertRaisesRegex(AppError, "existe no projeto.*não foi adicionada à equipe"):
                boards.create_sprint(CONFIG, "Sprint 28", "2027-02-01", "2027-02-28")

    def test_rejects_names_with_path_separators_before_calling_azure(self):
        with patch.object(boards, "team_iterations") as team_iterations:
            with self.assertRaises(AppError):
                boards.create_sprint(CONFIG, "Grupo\\Sprint", "2027-02-01", "2027-02-28")

        team_iterations.assert_not_called()


if __name__ == "__main__":
    unittest.main()
