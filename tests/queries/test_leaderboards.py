import tempfile
import unittest
from pathlib import Path

from skill_roi.fixtures import write_saas_support_fixture
from skill_roi.replay import replay_jsonl
from skill_roi.report import get_leaderboards, get_skill_roi_rows


class LeaderboardTests(unittest.TestCase):
    def test_fixture_hits_all_required_leaderboards_and_preserves_unknowns(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "saas_support_agent.jsonl"
            db = Path(tmp) / "roi.sqlite"
            write_saas_support_fixture(fixture)
            replay_jsonl(fixture, db)

            boards = get_leaderboards(db)
            self.assertIn("knowledge_base_answer", {r["skill_name"] for r in boards["high_call_low_success"]})
            self.assertIn("permission_check", {r["skill_name"] for r in boards["low_call_high_success"]})
            self.assertIn("knowledge_base_answer", {r["skill_name"] for r in boards["high_cost_low_usage"]})
            self.assertIn("refund_explanation", {r["skill_name"] for r in boards["high_human_correction"]})
            self.assertIn("orphan_tool", {r["skill_name"] for r in boards["no_owner"]})

            rows = {r["skill_name"]: r for r in get_skill_roi_rows(db)}
            self.assertGreater(rows["unknown_signal_skill"]["unknown_downstream_used_count"], 0)
            self.assertIsNone(rows["unknown_signal_skill"]["downstream_used_rate"])


if __name__ == "__main__":
    unittest.main()
