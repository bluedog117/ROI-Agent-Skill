import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from skill_roi.dashboard import write_dashboard
from skill_roi.eval_runner import evaluate_unknown_runs
from skill_roi.exporters import export_trace_bundle, import_trace_bundle
from skill_roi.fixtures import write_saas_support_fixture
from skill_roi.integrations import CustomAgentAdapter, LangChainToolAdapter, OpenAIToolCallAdapter
from skill_roi.notifications import write_owner_notifications
from skill_roi.replay import replay_jsonl
from skill_roi.retention import prune_raw_events


class ExtendedCapabilityTests(unittest.TestCase):
    def test_dashboard_eval_notifications_retention_and_export_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / "saas.jsonl"
            db = root / "roi.sqlite"
            write_saas_support_fixture(fixture)
            replay_jsonl(fixture, db)

            evaluated = evaluate_unknown_runs(db, default_success=False)
            self.assertGreater(evaluated, 0)

            dashboard = root / "dashboard.html"
            write_dashboard(db, dashboard)
            html = dashboard.read_text()
            self.assertIn("Skill ROI Dashboard", html)
            self.assertIn("knowledge_base_answer", html)

            notifications = root / "notifications.json"
            payloads = write_owner_notifications(db, notifications)
            self.assertTrue(payloads)
            self.assertIn("owner", payloads[0])

            bundle = root / "trace_bundle.json"
            export_trace_bundle(db, bundle, vendor="langfuse")
            imported_db = root / "imported.sqlite"
            imported = import_trace_bundle(bundle, imported_db)
            self.assertGreater(imported, 0)

            conn = sqlite3.connect(db)
            try:
                before = conn.execute("select count(*) from raw_events").fetchone()[0]
            finally:
                conn.close()
            removed = prune_raw_events(db, keep_days=0, now="2026-06-22T00:00:00+00:00")
            self.assertGreater(removed, 0)
            conn = sqlite3.connect(db)
            try:
                after = conn.execute("select count(*) from raw_events").fetchone()[0]
            finally:
                conn.close()
            self.assertLess(after, before)

    def test_framework_adapters_emit_sdk_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"

            custom = CustomAgentAdapter(jsonl_path=path)
            custom.run_task(
                task_id="custom-task",
                task_type="demo",
                task_summary="custom",
                skill_name="custom_skill",
                skill_version="1.0.0",
                trigger_reason="custom adapter",
                input_summary="input",
                output_summary="output",
            )

            langchain = LangChainToolAdapter(jsonl_path=path)
            langchain.invoke_tool(
                task_id="lc-task",
                tool_name="lc_tool",
                tool_version="1.0.0",
                func=lambda value: {"answer": value},
                tool_input={"value": 42},
            )

            openai = OpenAIToolCallAdapter(jsonl_path=path)
            openai.record_tool_call(
                task_id="openai-task",
                tool_call={"name": "search", "arguments": {"q": "billing"}},
                result={"ok": True},
            )

            events = [json.loads(line) for line in path.read_text().splitlines()]
            skill_names = {event.get("skill_name") for event in events if event["event_type"].startswith("skill")}
            self.assertTrue({"custom_skill", "lc_tool", "search"}.issubset(skill_names))


if __name__ == "__main__":
    unittest.main()
