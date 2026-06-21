import json
import tempfile
import unittest
from pathlib import Path

from skill_roi.sdk import SkillROIClient


class SdkTests(unittest.TestCase):
    def test_sdk_records_run_skill_usage_and_human_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "events.jsonl"
            client = SkillROIClient(jsonl_path=output)

            run_id = client.start_run(task_id="task-1", task_type="billing", task_summary="billing question")
            with client.track_skill(
                task_id="task-1",
                run_id=run_id,
                skill_name="billing_lookup",
                skill_version="1.0.0",
                trigger_reason="user asked billing",
                input_summary="account id",
            ) as invocation:
                invocation.set_output("invoice found", downstream_used=True, cost_usd=0.01)
            client.mark_human_override(run_id, corrected=True)
            client.end_run(run_id, task_id="task-1", task_success=True)

            events = [json.loads(line) for line in output.read_text().splitlines()]
            event_types = [event["event_type"] for event in events]
            self.assertIn("run_start", event_types)
            self.assertIn("skill_start", event_types)
            self.assertIn("skill_end", event_types)
            self.assertIn("downstream_used", event_types)
            self.assertIn("human_override", event_types)
            self.assertIn("run_end", event_types)


if __name__ == "__main__":
    unittest.main()
