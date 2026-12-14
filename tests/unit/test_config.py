import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from azure_planner import config
from azure_planner.server import public_config


class ConfigTests(unittest.TestCase):
    def test_old_work_item_type_settings_are_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(json.dumps({
                "organization": "example",
                "pbi_type": "Custom PBI",
                "task_type": "Custom Task",
            }), encoding="utf-8")
            with patch.object(config, "CONFIG_FILE", config_path):
                loaded = config.load_config()

        self.assertNotIn("pbi_type", loaded)
        self.assertNotIn("task_type", loaded)
        self.assertEqual(loaded["log_max_size_mb"], 10)
        self.assertEqual(loaded["log_retention_days"], 30)
        self.assertEqual(loaded["sprint_duration"], "30d")
        self.assertEqual(loaded["feriados_api_city_code"], "3304557")

    def test_save_persists_log_settings_without_type_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            with patch.object(config, "CONFIG_FILE", config_path):
                saved = config.save_config({
                    "organization": "example",
                    "pbi_type": "Custom PBI",
                    "task_type": "Custom Task",
                    "log_max_size_mb": 25,
                    "log_retention_days": 90,
                    "sprint_duration": "4 W",
                })
            written = json.loads(config_path.read_text(encoding="utf-8"))

        self.assertEqual(saved["log_max_size_mb"], 25)
        self.assertEqual(saved["log_retention_days"], 90)
        self.assertEqual(saved["sprint_duration"], "4w")
        self.assertNotIn("pbi_type", written)
        self.assertNotIn("task_type", written)

    def test_save_rejects_out_of_range_log_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(config, "CONFIG_FILE", Path(directory) / "config.json"):
                with self.assertRaises(config.AppError):
                    config.save_config({"log_max_size_mb": 0})

    def test_save_rejects_invalid_sprint_duration(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(config, "CONFIG_FILE", Path(directory) / "config.json"):
                for value in ("0d", "30", "521w", "3651d"):
                    with self.subTest(value=value), self.assertRaises(config.AppError):
                        config.save_config({"sprint_duration": value})

    def test_token_is_preserved_when_other_settings_are_saved_and_can_be_cleared(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            with patch.object(config, "CONFIG_FILE", path):
                config.save_config({"feriados_api_token": "secret-token"})
                saved = config.save_config({"organization": "example"})
                self.assertEqual(saved["feriados_api_token"], "secret-token")
                cleared = config.save_config({"clear_feriados_api_token": True})
        self.assertEqual(cleared["feriados_api_token"], "")

    def test_city_code_defaults_to_rio_when_empty_and_preserves_saved_value_if_omitted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            with patch.object(config, "CONFIG_FILE", path):
                saved = config.save_config({"feriados_api_city_code": "3550308"})
                preserved = config.save_config({"organization": "example"})
                defaulted = config.save_config({"feriados_api_city_code": ""})

        self.assertEqual(saved["feriados_api_city_code"], "3550308")
        self.assertEqual(preserved["feriados_api_city_code"], "3550308")
        self.assertEqual(defaulted["feriados_api_city_code"], "3304557")

    def test_city_code_must_be_a_seven_digit_ibge_code(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(config, "CONFIG_FILE", Path(directory) / "config.json"):
                for value in ("35503", "3304557/other", "12345678"):
                    with self.subTest(value=value), self.assertRaisesRegex(config.AppError, "Código IBGE"):
                        config.save_config({"feriados_api_city_code": value})

    def test_public_config_never_returns_the_api_token(self):
        visible = public_config({"organization": "example", "feriados_api_token": "secret-token"})
        self.assertNotIn("feriados_api_token", visible)
        self.assertTrue(visible["feriados_api_configured"])


if __name__ == "__main__":
    unittest.main()
