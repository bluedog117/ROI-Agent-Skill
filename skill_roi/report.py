from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import connect, rows


def get_skill_roi_rows(db_path: Path) -> List[Dict[str, Any]]:
    conn = connect(Path(db_path))
    try:
        return rows(
            conn,
            """
            SELECT
              si.skill_name,
              si.skill_version,
              COALESCE(si.owner, 'NO_OWNER') AS owner,
              COUNT(*) AS call_count,
              AVG(CASE
                WHEN ar.task_success IS NULL THEN NULL
                WHEN ar.task_success = 1 THEN 1.0
                ELSE 0.0
              END) AS task_success_rate,
              AVG(CASE
                WHEN si.downstream_used IS NULL THEN NULL
                WHEN si.downstream_used = 1 THEN 1.0
                ELSE 0.0
              END) AS downstream_used_rate,
              AVG(CASE
                WHEN ar.human_override IS NULL THEN NULL
                WHEN ar.human_override = 1 THEN 1.0
                ELSE 0.0
              END) AS human_override_rate,
              AVG(CASE
                WHEN si.human_corrected IS NULL THEN NULL
                WHEN si.human_corrected = 1 THEN 1.0
                ELSE 0.0
              END) AS human_corrected_rate,
              COUNT(CASE WHEN ar.task_success IS NULL THEN 1 END) AS unknown_task_success_count,
              COUNT(CASE WHEN si.downstream_used IS NULL THEN 1 END) AS unknown_downstream_used_count,
              SUM(COALESCE(si.cost_usd, 0)) AS total_cost_usd,
              AVG(si.latency_ms) AS avg_latency_ms,
              COUNT(CASE WHEN si.failure_tag IS NOT NULL THEN 1 END) AS failure_count
            FROM skill_invocations si
            JOIN agent_runs ar ON ar.run_id = si.run_id
            GROUP BY si.skill_name, si.skill_version, owner
            ORDER BY call_count DESC
            """,
        )
    finally:
        conn.close()


def get_leaderboards(db_path: Path) -> Dict[str, List[Dict[str, Any]]]:
    all_rows = get_skill_roi_rows(db_path)
    boards = {
        "high_call_low_success": [],
        "low_call_high_success": [],
        "high_cost_low_usage": [],
        "high_human_correction": [],
        "no_owner": [],
    }
    for row in all_rows:
        success = row["task_success_rate"]
        used = row["downstream_used_rate"]
        corrected = row["human_corrected_rate"] or 0
        override = row["human_override_rate"] or 0
        if row["call_count"] >= 100 and success is not None and success < 0.50:
            boards["high_call_low_success"].append(row)
        if 10 <= row["call_count"] <= 100 and success is not None and used is not None and success >= 0.80 and used >= 0.70:
            boards["low_call_high_success"].append(row)
        if row["total_cost_usd"] >= 50 and used is not None and used < 0.30:
            boards["high_cost_low_usage"].append(row)
        if row["call_count"] >= 50 and (corrected >= 0.20 or override >= 0.20):
            boards["high_human_correction"].append(row)
        if row["owner"] == "NO_OWNER":
            boards["no_owner"].append(row)
    boards["high_call_low_success"].sort(key=lambda r: (-r["call_count"], r["task_success_rate"] or 0))
    boards["low_call_high_success"].sort(key=lambda r: (-(r["task_success_rate"] or 0), -(r["downstream_used_rate"] or 0)))
    boards["high_cost_low_usage"].sort(key=lambda r: -r["total_cost_usd"])
    boards["high_human_correction"].sort(key=lambda r: -max(r["human_corrected_rate"] or 0, r["human_override_rate"] or 0))
    boards["no_owner"].sort(key=lambda r: (-r["call_count"], -r["total_cost_usd"]))
    return boards


def overall_metrics(db_path: Path) -> Dict[str, Optional[float]]:
    rows_ = get_skill_roi_rows(db_path)
    total_cost = sum(row["total_cost_usd"] or 0 for row in rows_)
    total_calls = sum(row["call_count"] for row in rows_)
    known_success_calls = sum(
        row["call_count"] - row["unknown_task_success_count"] for row in rows_
    )
    success_weight = sum(
        (row["task_success_rate"] or 0) * (row["call_count"] - row["unknown_task_success_count"])
        for row in rows_
    )
    success_rate = None if known_success_calls == 0 else success_weight / known_success_calls
    cost_per_success = None if success_weight == 0 else total_cost / success_weight
    return {
        "total_cost_usd": total_cost,
        "total_calls": total_calls,
        "success_rate": success_rate,
        "cost_per_success": cost_per_success,
    }
