import unittest

from skill_roi.schemas import SchemaError, validate_event


class EventSchemaTests(unittest.TestCase):
    def test_missing_required_task_id_fails(self):
        with self.assertRaises(SchemaError):
            validate_event({"event_type": "run_start", "run_id": "r1"})

    def test_missing_required_skill_name_fails(self):
        with self.assertRaises(SchemaError):
            validate_event(
                {
                    "event_type": "skill_start",
                    "task_id": "t1",
                    "run_id": "r1",
                    "invocation_id": "i1",
                    "skill_version": "1.0.0",
                    "trigger_reason": "planner",
                    "input_summary": "input",
                }
            )

    def test_downstream_used_allows_null(self):
        event = validate_event(
            {
                "event_type": "skill_end",
                "task_id": "t1",
                "run_id": "r1",
                "invocation_id": "i1",
                "skill_name": "kb_answer",
                "skill_version": "1.0.0",
                "output_summary": "answer",
                "downstream_used": None,
            }
        )
        self.assertIsNone(event["downstream_used"])


if __name__ == "__main__":
    unittest.main()
