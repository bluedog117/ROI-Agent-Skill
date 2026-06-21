import tempfile
import unittest
from pathlib import Path

from skill_roi.fixtures import write_baseline_fixture, write_candidate_bad_fixture
from skill_roi.ci_gate import compare_fixtures


class CiGateTests(unittest.TestCase):
    def test_ci_gate_fails_when_cost_rises_and_success_drops(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.jsonl"
            candidate = Path(tmp) / "candidate_bad.jsonl"
            write_baseline_fixture(baseline)
            write_candidate_bad_fixture(candidate)

            result = compare_fixtures(baseline, candidate)

            self.assertFalse(result.passed)
            self.assertGreater(result.candidate_cost_per_success, result.baseline_cost_per_success)
            self.assertLess(result.candidate_success_rate, result.baseline_success_rate)


if __name__ == "__main__":
    unittest.main()
