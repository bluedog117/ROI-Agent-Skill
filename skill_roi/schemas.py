from datetime import datetime, timezone
from typing import Any, Dict


class SchemaError(ValueError):
    pass


EVENT_REQUIRED_FIELDS = {
    "run_start": ["event_type", "task_id", "run_id"],
    "run_end": ["event_type", "task_id", "run_id"],
    "skill_start": [
        "event_type",
        "task_id",
        "run_id",
        "invocation_id",
        "skill_name",
        "skill_version",
        "trigger_reason",
        "input_summary",
    ],
    "skill_end": [
        "event_type",
        "task_id",
        "run_id",
        "invocation_id",
        "skill_name",
        "skill_version",
        "output_summary",
    ],
    "downstream_used": ["event_type", "invocation_id", "downstream_used"],
    "human_override": ["event_type", "run_id", "human_override"],
    "human_correction": ["event_type", "invocation_id", "human_corrected"],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_event(event: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(event, dict):
        raise SchemaError("event must be an object")
    event_type = event.get("event_type")
    if event_type not in EVENT_REQUIRED_FIELDS:
        raise SchemaError(f"unknown event_type: {event_type!r}")

    missing = [field for field in EVENT_REQUIRED_FIELDS[event_type] if field not in event]
    if missing:
        raise SchemaError(f"missing required field(s): {', '.join(missing)}")

    normalized = dict(event)
    normalized.setdefault("created_at", utc_now())

    for bool_field in (
        "task_success",
        "human_override",
        "downstream_used",
        "skill_success",
        "human_corrected",
    ):
        if bool_field in normalized and normalized[bool_field] is not None and not isinstance(normalized[bool_field], bool):
            raise SchemaError(f"{bool_field} must be boolean or null")

    return normalized
