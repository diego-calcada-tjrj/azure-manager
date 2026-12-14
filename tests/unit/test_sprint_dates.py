import unittest
from datetime import date
from unittest.mock import patch

from azure_planner import boards
from azure_planner.config import AppError


CONFIG = {
    "organization": "https://dev.azure.com/example",
    "project": "Example",
    "team": "Team",
}
ITERATION = {
    "id": "iteration-1",
    "path": "\\Example\\Iteration\\Sprint 1",
    "name": "Sprint 1",
    "start": date(2026, 12, 1),
    "finish": date(2026, 12, 14),
}
PROJECT_ITERATION_TREE = {
    "path": "Example",
    "children": [{
        "path": "Example\\Iteration",
        "children": [{"path": "Example\\Iteration\\Sprint 1", "id": "iteration-1"}],
    }],
}


class SprintDateUpdateTests(unittest.TestCase):
    def test_updates_dates_for_an_iteration_assigned_to_the_team(self):
        with patch.object(boards, "team_iterations", return_value=([ITERATION], ITERATION)), patch.object(
            boards, "run_az", side_effect=[PROJECT_ITERATION_TREE, {"id": "iteration-1"}]
        ) as run_az:
            result = boards.update_sprint_dates(CONFIG, "iteration-1", "2026-12-02", "2026-12-15")

        self.assertEqual(result, {"id": "iteration-1"})
        self.assertEqual(run_az.call_args_list[0].args[0][:4], [
            "boards", "iteration", "project", "list",
        ])
        self.assertEqual(run_az.call_args_list[1].args[0], [
            "boards", "iteration", "project", "update",
            "--path", "Example\\Iteration\\Sprint 1",
            "--start-date", "2026-12-02",
            "--finish-date", "2026-12-15",
            "--org", CONFIG["organization"], "--project", CONFIG["project"], "--output", "json",
        ])

    def test_rejects_invalid_date_range_before_calling_azure(self):
        with patch.object(boards, "run_az") as run_az:
            with self.assertRaises(AppError):
                boards.update_sprint_dates(CONFIG, "iteration-1", "2026-12-15", "2026-12-02")

        run_az.assert_not_called()

    def test_rejects_iterations_outside_the_configured_team(self):
        with patch.object(boards, "team_iterations", return_value=([ITERATION], ITERATION)), patch.object(
            boards, "run_az"
        ) as run_az:
            with self.assertRaises(AppError):
                boards.update_sprint_dates(CONFIG, "other-iteration", "2026-12-02", "2026-12-15")

        run_az.assert_not_called()


if __name__ == "__main__":
    unittest.main()
