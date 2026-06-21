import tempfile
from dataclasses import dataclass
from pathlib import Path

from .replay import replay_jsonl
from .report import overall_metrics


@dataclass
class GateResult:
    passed: bool
    baseline_success_rate: float
    candidate_success_rate: float
    baseline_cost_per_success: float
    candidate_cost_per_success: float
    reason: str


def compare_fixtures(
    baseline_jsonl: Path,
    candidate_jsonl: Path,
    max_cost_increase: float = 0.10,
    min_success_drop: float = 0.0,
) -> GateResult:
    with tempfile.TemporaryDirectory() as tmp:
        baseline_db = Path(tmp) / "baseline.sqlite"
        candidate_db = Path(tmp) / "candidate.sqlite"
        replay_jsonl(Path(baseline_jsonl), baseline_db)
        replay_jsonl(Path(candidate_jsonl), candidate_db)
        base = overall_metrics(baseline_db)
        cand = overall_metrics(candidate_db)
    base_success = float(base["success_rate"] or 0)
    cand_success = float(cand["success_rate"] or 0)
    base_cps = float(base["cost_per_success"] or 0)
    cand_cps = float(cand["cost_per_success"] or 0)
    failed = cand_cps > base_cps * (1 + max_cost_increase) and cand_success < base_success - min_success_drop
    return GateResult(
        passed=not failed,
        baseline_success_rate=base_success,
        candidate_success_rate=cand_success,
        baseline_cost_per_success=base_cps,
        candidate_cost_per_success=cand_cps,
        reason="cost_per_success_regression_and_success_drop" if failed else "within_threshold",
    )
