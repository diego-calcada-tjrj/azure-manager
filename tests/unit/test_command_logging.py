import json
import logging
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from azure_planner.commands import SizeAndAgeRotatingFileHandler


class PersistentCommandLogTests(unittest.TestCase):
    def test_rotates_by_size_and_keeps_json_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "commands.log"
            handler = SizeAndAgeRotatingFileHandler(path, max_bytes=100, retention_days=30)
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger = logging.Logger(f"test-{id(self)}")
            logger.addHandler(handler)
            try:
                for index in range(4):
                    logger.info(json.dumps({"index": index, "response": "x" * 50}))
            finally:
                logger.removeHandler(handler)
                handler.close()

            files = list(Path(directory).glob("commands.log*"))
            self.assertGreater(len(files), 1)
            entries = [json.loads(line) for file in files for line in file.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted(entry["index"] for entry in entries), list(range(4)))

    def test_removes_files_older_than_retention(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "commands.log"
            expired = Path(directory) / "commands.log.20200101-000000.log"
            expired.write_text("old", encoding="utf-8")
            old_time = (datetime.now() - timedelta(days=3)).timestamp()
            os.utime(expired, (old_time, old_time))

            handler = SizeAndAgeRotatingFileHandler(path, max_bytes=100, retention_days=1)
            handler.close()

            self.assertFalse(expired.exists())


if __name__ == "__main__":
    unittest.main()
