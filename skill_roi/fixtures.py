import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def write_jsonl(path: Path, events: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for event in events:
            fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


def write_saas_support_fixture(path: Path) -> None:
    write_jsonl(path, saas_support_events())


def write_baseline_fixture(path: Path) -> None:
    write_jsonl(path, comparison_events("baseline", count=60, success_rate=0.85, cost=0.05))


def write_candidate_bad_fixture(path: Path) -> None:
    write_jsonl(path, comparison_events("candidate", count=60, success_rate=0.55, cost=0.25))


def saas_support_events() -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    specs = [
        ("subscription_status", "1.0.0", "support-platform", 80, 0.91, 0.88, 0.02, 0.00, "subscription status lookup"),
        ("refund_explanation", "1.0.0", "refund-team", 70, 0.62, 0.44, 0.20, 0.35, "refund explanation draft"),
        ("knowledge_base_answer", "1.0.0", "kb-team", 120, 0.39, 0.21, 0.80, 0.05, "product knowledge base answer"),
        ("permission_check", "1.0.0", "iam-team", 30, 0.84, 0.79, 0.01, 0.00, "permission check"),
        ("billing_lookup", "1.0.0", "billing-team", 65, 0.76, 0.72, 0.12, 0.05, "billing lookup"),
        ("orphan_tool", "0.1.0", None, 15, 0.40, 0.20, 0.05, 0.00, "unowned legacy tool"),
    ]
    idx = 0
    for skill_name, version, owner, count, success_rate, used_rate, cost, correction_rate, reason in specs:
        for i in range(count):
            success = i < int(count * success_rate)
            used = i < int(count * used_rate)
            corrected = i < int(count * correction_rate)
            events.extend(
                invocation_events(
                    idx,
                    skill_name,
                    version,
                    owner,
                    reason,
                    success,
                    used,
                    corrected,
                    cost,
                )
            )
            idx += 1
    for i in range(5):
        events.extend(
            invocation_events(
                idx,
                "unknown_signal_skill",
                "1.0.0",
                "research-team",
                "missing downstream marker",
                None,
                None,
                False,
                0.03,
            )
        )
        idx += 1
    return events


def comparison_events(prefix: str, count: int, success_rate: float, cost: float) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for i in range(count):
        events.extend(
            invocation_events(
                i,
                f"{prefix}_skill",
                "1.0.0",
                "owner",
                "comparison",
                i < int(count * success_rate),
                True,
                False,
                cost,
                task_prefix=prefix,
            )
        )
    return events


def invocation_events(
    idx: int,
    skill_name: str,
    skill_version: str,
    owner: Optional[str],
    trigger_reason: str,
    task_success: Optional[bool],
    downstream_used: Optional[bool],
    human_corrected: bool,
    cost_usd: float,
    task_prefix: str = "task",
) -> List[Dict[str, Any]]:
    task_id = f"{task_prefix}-{idx:04d}"
    run_id = f"run-{task_prefix}-{idx:04d}"
    invocation_id = f"inv-{task_prefix}-{idx:04d}"
    base_time = f"2026-06-21T10:{idx % 60:02d}:00+00:00"
    task_type = skill_name
    total_cost = cost_usd
    return [
        {
            "event_type": "run_start",
            "task_id": task_id,
            "run_id": run_id,
            "task_type": task_type,
            "task_summary": f"{trigger_reason} request {idx}",
            "started_at": base_time,
            "created_at": base_time,
        },
        {
            "event_type": "skill_start",
            "task_id": task_id,
            "run_id": run_id,
            "invocation_id": invocation_id,
            "skill_name": skill_name,
            "skill_version": skill_version,
            "owner": owner,
            "trigger_reason": trigger_reason,
            "input_summary": f"input for {skill_name}",
            "created_at": base_time,
        },
        {
            "event_type": "skill_end",
            "task_id": task_id,
            "run_id": run_id,
            "invocation_id": invocation_id,
            "skill_name": skill_name,
            "skill_version": skill_version,
            "owner": owner,
            "output_summary": f"output from {skill_name}",
            "downstream_used": downstream_used,
            "skill_success": task_success,
            "human_corrected": human_corrected,
            "latency_ms": 100 + idx,
            "cost_usd": cost_usd,
            "failure_tag": None if task_success or task_success is None else "low_quality",
            "created_at": base_time,
        },
        {
            "event_type": "run_end",
            "task_id": task_id,
            "run_id": run_id,
            "task_success": task_success,
            "human_override": human_corrected,
            "failure_tag": None if task_success or task_success is None else "task_failed",
            "latency_ms": 200 + idx,
            "total_cost_usd": total_cost,
            "ended_at": base_time,
            "created_at": base_time,
        },
    ]
