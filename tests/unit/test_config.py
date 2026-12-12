import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from azure_planner import config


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
                })
            written = json.loads(config_path.read_text(encoding="utf-8"))

        self.assertEqual(saved["log_max_size_mb"], 25)
        self.assertEqual(saved["log_retention_days"], 90)
        self.assertNotIn("pbi_type", written)
        self.assertNotIn("task_type", written)

    def test_save_rejects_out_of_range_log_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(config, "CONFIG_FILE", Path(directory) / "config.json"):
                with self.assertRaises(config.AppError):
                    config.save_config({"log_max_size_mb": 0})


if __name__ == "__main__":
    unittest.main()
