import sqlite3
import tempfile
import unittest
from pathlib import Path

from skill_roi.fixtures import write_saas_support_fixture
from skill_roi.replay import replay_jsonl


class ReplayTests(unittest.TestCase):
    def test_replay_fixture_writes_core_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "saas_support_agent.jsonl"
            db = Path(tmp) / "roi.sqlite"
            write_saas_support_fixture(fixture)

            replay_jsonl(fixture, db)

            conn = sqlite3.connect(db)
            try:
                invocations = conn.execute("select count(*) from skill_invocations").fetchone()[0]
                runs = conn.execute("select count(*) from agent_runs").fetchone()[0]
                registry = conn.execute("select count(*) from skill_registry").fetchone()[0]
            finally:
                conn.close()
            self.assertGreaterEqual(invocations, 100)
            self.assertGreater(runs, 0)
            self.assertGreaterEqual(registry, 5)


if __name__ == "__main__":
    unittest.main()
