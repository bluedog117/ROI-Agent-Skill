import tempfile
import unittest
from pathlib import Path

from skill_roi.fixtures import write_saas_support_fixture
from skill_roi.replay import replay_jsonl
from skill_roi.weekly_report import write_weekly_report


class WeeklyReportTests(unittest.TestCase):
    def test_weekly_report_contains_leaderboards_recommendations_and_data_quality(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "saas_support_agent.jsonl"
            db = Path(tmp) / "roi.sqlite"
            report = Path(tmp) / "weekly.md"
            write_saas_support_fixture(fixture)
            replay_jsonl(fixture, db)

            write_weekly_report(db, report)

            text = report.read_text()
            self.assertIn("高调用低成功", text)
            self.assertIn("Top recommendations", text)
            self.assertIn("数据质量告警", text)


if __name__ == "__main__":
    unittest.main()
