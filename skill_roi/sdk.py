import json
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

from .schemas import utc_now, validate_event


class SkillInvocation:
    def __init__(self, client: "SkillROIClient", event: Dict[str, Any]):
        self.client = client
        self.start_event = event
        self.invocation_id = event["invocation_id"]
        self.output_summary = ""
        self.downstream_used: Optional[bool] = None
        self.cost_usd: Optional[float] = None
        self.skill_success: Optional[bool] = None
        self.human_corrected = False
        self.started = time.time()

    def set_output(
        self,
        output_summary: str,
        downstream_used: Optional[bool] = None,
        cost_usd: Optional[float] = None,
        skill_success: Optional[bool] = None,
        human_corrected: bool = False,
    ) -> None:
        self.output_summary = output_summary
        self.downstream_used = downstream_used
        self.cost_usd = cost_usd
        self.skill_success = skill_success
        self.human_corrected = human_corrected


class SkillROIClient:
    def __init__(self, jsonl_path: Path):
        self.jsonl_path = Path(jsonl_path)
        self.jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, event: Dict[str, Any]) -> Dict[str, Any]:
        event = validate_event(event)
        with self.jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
        return event

    def start_run(self, task_id: str, task_type: str = "", task_summary: str = "", run_id: Optional[str] = None) -> str:
        run_id = run_id or f"run-{uuid.uuid4().hex}"
        self.emit(
            {
                "event_type": "run_start",
                "task_id": task_id,
                "run_id": run_id,
                "task_type": task_type,
                "task_summary": task_summary,
                "started_at": utc_now(),
            }
        )
        return run_id

    def end_run(
        self,
        run_id: str,
        task_id: str,
        task_success: Optional[bool],
        human_override: Optional[bool] = None,
        total_cost_usd: Optional[float] = None,
        failure_tag: Optional[str] = None,
    ) -> None:
        self.emit(
            {
                "event_type": "run_end",
                "task_id": task_id,
                "run_id": run_id,
                "task_success": task_success,
                "human_override": human_override,
                "total_cost_usd": total_cost_usd,
                "failure_tag": failure_tag,
                "ended_at": utc_now(),
            }
        )

    @contextmanager
    def track_skill(
        self,
        task_id: str,
        run_id: str,
        skill_name: str,
        skill_version: str,
        trigger_reason: str,
        input_summary: str,
        owner: Optional[str] = None,
    ) -> Iterator[SkillInvocation]:
        invocation_id = f"inv-{uuid.uuid4().hex}"
        start = {
            "event_type": "skill_start",
            "task_id": task_id,
            "run_id": run_id,
            "invocation_id": invocation_id,
            "skill_name": skill_name,
            "skill_version": skill_version,
            "owner": owner,
            "trigger_reason": trigger_reason,
            "input_summary": input_summary,
        }
        self.emit(start)
        invocation = SkillInvocation(self, start)
        try:
            yield invocation
        finally:
            self.emit(
                {
                    "event_type": "skill_end",
                    "task_id": task_id,
                    "run_id": run_id,
                    "invocation_id": invocation_id,
                    "skill_name": skill_name,
                    "skill_version": skill_version,
                    "owner": owner,
                    "output_summary": invocation.output_summary,
                    "downstream_used": invocation.downstream_used,
                    "skill_success": invocation.skill_success,
                    "human_corrected": invocation.human_corrected,
                    "latency_ms": int((time.time() - invocation.started) * 1000),
                    "cost_usd": invocation.cost_usd,
                }
            )
            if invocation.downstream_used is not None:
                self.mark_downstream_used(invocation_id, invocation.downstream_used)
            if invocation.human_corrected:
                self.mark_human_corrected(invocation_id, True)

    def mark_downstream_used(self, invocation_id: str, used: Optional[bool]) -> None:
        self.emit({"event_type": "downstream_used", "invocation_id": invocation_id, "downstream_used": used})

    def mark_human_override(self, run_id: str, corrected: bool = True) -> None:
        self.emit({"event_type": "human_override", "run_id": run_id, "human_override": corrected})

    def mark_human_corrected(self, invocation_id: str, corrected: bool = True) -> None:
        self.emit({"event_type": "human_correction", "invocation_id": invocation_id, "human_corrected": corrected})
