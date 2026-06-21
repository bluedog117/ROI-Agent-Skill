import json
from pathlib import Path
from typing import Any, Dict, List

from .report import get_leaderboards


def _rec(row: Dict[str, Any], recommendation: str, reason: str, confidence: str, next_action: str) -> Dict[str, Any]:
    evidence = {
        "call_count": row["call_count"],
        "task_success_rate": row["task_success_rate"],
        "downstream_used_rate": row["downstream_used_rate"],
        "human_corrected_rate": row["human_corrected_rate"],
        "human_override_rate": row["human_override_rate"],
        "total_cost_usd": row["total_cost_usd"],
        "unknown_task_success_count": row["unknown_task_success_count"],
        "unknown_downstream_used_count": row["unknown_downstream_used_count"],
    }
    return {
        "skill_name": row["skill_name"],
        "skill_version": row["skill_version"],
        "recommendation": recommendation,
        "reason": reason,
        "confidence": confidence,
        "next_action": next_action,
        "evidence": evidence,
    }


def generate_recommendations(db_path: Path) -> List[Dict[str, Any]]:
    boards = get_leaderboards(db_path)
    recs: List[Dict[str, Any]] = []
    for row in boards["high_call_low_success"]:
        recs.append(
            _rec(
                row,
                "freeze_or_split",
                "high call count with low task success; likely context pollution",
                "high" if (row["downstream_used_rate"] or 1) < 0.30 else "medium",
                "freeze broad trigger, split by intent, and add retrieval/filter tests",
            )
        )
    for row in boards["low_call_high_success"]:
        recs.append(
            _rec(
                row,
                "expand_trigger",
                "low call count with high success and downstream use",
                "medium",
                "move trigger earlier for matching task types",
            )
        )
    for row in boards["high_cost_low_usage"]:
        recs.append(
            _rec(
                row,
                "lazy_load_or_cache",
                "high total cost with low downstream use",
                "high",
                "add cheap prefilter, cache deterministic outputs, or lazy load",
            )
        )
    for row in boards["high_human_correction"]:
        recs.append(
            _rec(
                row,
                "add_review",
                "frequent human correction or override",
                "medium",
                "convert free-form output to schema or human approval workflow",
            )
        )
    for row in boards["no_owner"]:
        recs.append(
            _rec(
                row,
                "assign_owner",
                "skill has no owner",
                "high",
                "assign an owner before new releases; freeze if nobody accepts ownership",
            )
        )
    return recs


def write_recommendations(db_path: Path, out_path: Path) -> List[Dict[str, Any]]:
    recs = generate_recommendations(db_path)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(recs, ensure_ascii=False, indent=2), encoding="utf-8")
    return recs
