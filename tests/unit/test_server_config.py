import unittest
from unittest.mock import patch

from azure_planner import server


class ServerConfigTests(unittest.TestCase):
    def test_creating_sprint_uses_saved_config_without_rewriting_it(self):
        saved_config = {
            "organization": "https://dev.azure.com/example",
            "project": "Example",
            "team": "Team",
            "feriados_api_token": "stored-token",
        }
        payload = {
            "name": "Sprint 28",
            "start": "2027-02-01",
            "finish": "2027-02-28",
            "team_days_off": [],
        }
        handler = object.__new__(server.Handler)
        handler.path = "/api/sprints/create"

        with patch.object(server.Handler, "body_json", return_value=payload), patch.object(
            server.Handler, "send_json"
        ), patch.object(server, "load_config", return_value=saved_config) as load_config, patch.object(
            server, "save_config"
        ) as save_config, patch.object(server, "create_sprint", return_value={"id": "new-sprint"}) as create_sprint:
            handler.do_POST()

        load_config.assert_called_once_with()
        save_config.assert_not_called()
        self.assertEqual(create_sprint.call_args.args[0], saved_config)

    def test_reloading_sprints_does_not_rewrite_saved_config(self):
        saved_config = {"organization": "https://dev.azure.com/example", "feriados_api_token": "stored-token"}
        handler = object.__new__(server.Handler)
        handler.path = "/api/sprints"

        with patch.object(server.Handler, "body_json", return_value={"older": 1, "newer": -1}), patch.object(
            server.Handler, "send_json"
        ), patch.object(server, "load_config", return_value=saved_config) as load_config, patch.object(
            server, "save_config"
        ) as save_config, patch.object(server, "sprint_window", return_value={"sprints": []}) as sprint_window:
            handler.do_POST()

        load_config.assert_called_once_with()
        save_config.assert_not_called()
        self.assertEqual(sprint_window.call_args.args[0], saved_config)


if __name__ == "__main__":
    unittest.main()
