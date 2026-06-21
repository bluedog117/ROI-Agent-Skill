import tempfile
import unittest
from pathlib import Path

from skill_roi.fixtures import write_saas_support_fixture
from skill_roi.recommendations import generate_recommendations
from skill_roi.replay import replay_jsonl


class RecommendationTests(unittest.TestCase):
    def test_recommendations_include_governance_actions_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "saas_support_agent.jsonl"
            db = Path(tmp) / "roi.sqlite"
            write_saas_support_fixture(fixture)
            replay_jsonl(fixture, db)

            recs = generate_recommendations(db)
            actions = {r["recommendation"] for r in recs}
            self.assertTrue({"freeze_or_split", "expand_trigger", "add_review", "assign_owner"}.issubset(actions))
            for rec in recs:
                self.assertIn("skill_name", rec)
                self.assertIn("skill_version", rec)
                self.assertIn("reason", rec)
                self.assertIn("confidence", rec)
                self.assertIn("next_action", rec)
                self.assertIn("evidence", rec)


if __name__ == "__main__":
    unittest.main()
