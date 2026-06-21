import json
import tempfile
import unittest
from pathlib import Path

from skill_roi.api import CollectorApp


class CollectorTests(unittest.TestCase):
    def test_invalid_event_returns_422_and_valid_event_is_stored(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = CollectorApp(db_path=Path(tmp) / "collector.sqlite")

            invalid_status, invalid_body = app.handle_event({"event_type": "run_start", "run_id": "r1"})
            self.assertEqual(invalid_status, 422)
            self.assertIn("task_id", invalid_body["error"])

            valid_status, valid_body = app.handle_event(
                {
                    "event_type": "run_start",
                    "task_id": "t1",
                    "run_id": "r1",
                    "task_type": "billing",
                    "task_summary": "question",
                }
            )
            self.assertEqual(valid_status, 202)
            self.assertEqual(valid_body["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
