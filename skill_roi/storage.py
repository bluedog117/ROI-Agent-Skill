import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .schemas import validate_event


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def bool_to_int(value: Optional[bool]) -> Optional[int]:
    if value is None:
        return None
    return 1 if value else 0


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS raw_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agent_runs (
            task_id TEXT NOT NULL,
            run_id TEXT PRIMARY KEY,
            user_segment TEXT,
            task_type TEXT,
            task_summary TEXT,
            task_success INTEGER,
            human_override INTEGER,
            failure_tag TEXT,
            started_at TEXT,
            ended_at TEXT,
            latency_ms INTEGER,
            total_cost_usd REAL,
            trace_integrity TEXT DEFAULT 'complete'
        );

        CREATE TABLE IF NOT EXISTS skill_invocations (
            invocation_id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            skill_version TEXT NOT NULL,
            owner TEXT,
            trigger_reason TEXT,
            input_summary TEXT,
            output_summary TEXT,
            downstream_used INTEGER,
            skill_success INTEGER,
            human_corrected INTEGER,
            latency_ms INTEGER,
            cost_usd REAL,
            failure_tag TEXT,
            created_at TEXT,
            FOREIGN KEY(run_id) REFERENCES agent_runs(run_id)
        );

        CREATE TABLE IF NOT EXISTS skill_registry (
            skill_name TEXT NOT NULL,
            skill_version TEXT NOT NULL,
            owner TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            expected_inputs TEXT NOT NULL DEFAULT '{}',
            expected_outputs TEXT NOT NULL DEFAULT '{}',
            cost_budget_usd REAL,
            success_definition TEXT NOT NULL DEFAULT 'task_success and downstream_used',
            PRIMARY KEY(skill_name, skill_version)
        );

        CREATE TABLE IF NOT EXISTS eval_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            result TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()


def ingest_event(conn: sqlite3.Connection, event: Dict[str, Any]) -> Dict[str, Any]:
    event = validate_event(event)
    conn.execute(
        "INSERT INTO raw_events(event_type, payload, created_at) VALUES (?, ?, ?)",
        (event["event_type"], json.dumps(event, ensure_ascii=False, sort_keys=True), event["created_at"]),
    )
    handler = {
        "run_start": _ingest_run_start,
        "run_end": _ingest_run_end,
        "skill_start": _ingest_skill_start,
        "skill_end": _ingest_skill_end,
        "downstream_used": _ingest_downstream_used,
        "human_override": _ingest_human_override,
        "human_correction": _ingest_human_correction,
    }[event["event_type"]]
    handler(conn, event)
    conn.commit()
    return event


def ingest_events(conn: sqlite3.Connection, events: Iterable[Dict[str, Any]]) -> int:
    count = 0
    for event in events:
        ingest_event(conn, event)
        count += 1
    return count


def _ingest_run_start(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO agent_runs(task_id, run_id, user_segment, task_type, task_summary, started_at, trace_integrity)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(run_id) DO UPDATE SET
          task_id=excluded.task_id,
          user_segment=excluded.user_segment,
          task_type=excluded.task_type,
          task_summary=excluded.task_summary,
          started_at=excluded.started_at
        """,
        (
            event["task_id"],
            event["run_id"],
            event.get("user_segment"),
            event.get("task_type"),
            event.get("task_summary"),
            event.get("started_at", event["created_at"]),
            event.get("trace_integrity", "complete"),
        ),
    )


def _ingest_run_end(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO agent_runs(task_id, run_id, task_success, human_override, failure_tag, ended_at, latency_ms, total_cost_usd)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(run_id) DO UPDATE SET
          task_success=excluded.task_success,
          human_override=COALESCE(agent_runs.human_override, excluded.human_override),
          failure_tag=excluded.failure_tag,
          ended_at=excluded.ended_at,
          latency_ms=excluded.latency_ms,
          total_cost_usd=excluded.total_cost_usd
        """,
        (
            event["task_id"],
            event["run_id"],
            bool_to_int(event.get("task_success")),
            bool_to_int(event.get("human_override")),
            event.get("failure_tag"),
            event.get("ended_at", event["created_at"]),
            event.get("latency_ms"),
            event.get("total_cost_usd"),
        ),
    )


def _upsert_registry(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO skill_registry(skill_name, skill_version, owner, status, expected_inputs, expected_outputs, cost_budget_usd, success_definition)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(skill_name, skill_version) DO UPDATE SET
          owner=COALESCE(skill_registry.owner, excluded.owner)
        """,
        (
            event["skill_name"],
            event["skill_version"],
            event.get("owner"),
            event.get("status", "active"),
            json.dumps(event.get("expected_inputs", {}), ensure_ascii=False),
            json.dumps(event.get("expected_outputs", {}), ensure_ascii=False),
            event.get("cost_budget_usd"),
            event.get("success_definition", "task_success and downstream_used"),
        ),
    )


def _ingest_skill_start(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    _upsert_registry(conn, event)
    conn.execute(
        """
        INSERT INTO skill_invocations(
          invocation_id, run_id, task_id, skill_name, skill_version, owner,
          trigger_reason, input_summary, human_corrected, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(invocation_id) DO UPDATE SET
          trigger_reason=excluded.trigger_reason,
          input_summary=excluded.input_summary
        """,
        (
            event["invocation_id"],
            event["run_id"],
            event["task_id"],
            event["skill_name"],
            event["skill_version"],
            event.get("owner"),
            event.get("trigger_reason"),
            event.get("input_summary"),
            bool_to_int(event.get("human_corrected", False)),
            event["created_at"],
        ),
    )


def _ingest_skill_end(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    _upsert_registry(conn, event)
    conn.execute(
        """
        INSERT INTO skill_invocations(
          invocation_id, run_id, task_id, skill_name, skill_version, owner,
          output_summary, downstream_used, skill_success, human_corrected,
          latency_ms, cost_usd, failure_tag, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(invocation_id) DO UPDATE SET
          output_summary=excluded.output_summary,
          downstream_used=excluded.downstream_used,
          skill_success=excluded.skill_success,
          human_corrected=COALESCE(excluded.human_corrected, skill_invocations.human_corrected),
          latency_ms=excluded.latency_ms,
          cost_usd=excluded.cost_usd,
          failure_tag=excluded.failure_tag,
          owner=COALESCE(skill_invocations.owner, excluded.owner)
        """,
        (
            event["invocation_id"],
            event["run_id"],
            event["task_id"],
            event["skill_name"],
            event["skill_version"],
            event.get("owner"),
            event.get("output_summary"),
            bool_to_int(event.get("downstream_used")),
            bool_to_int(event.get("skill_success")),
            bool_to_int(event.get("human_corrected")),
            event.get("latency_ms"),
            event.get("cost_usd"),
            event.get("failure_tag"),
            event["created_at"],
        ),
    )


def _ingest_downstream_used(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        "UPDATE skill_invocations SET downstream_used=? WHERE invocation_id=?",
        (bool_to_int(event.get("downstream_used")), event["invocation_id"]),
    )


def _ingest_human_override(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        "UPDATE agent_runs SET human_override=? WHERE run_id=?",
        (bool_to_int(event.get("human_override")), event["run_id"]),
    )


def _ingest_human_correction(conn: sqlite3.Connection, event: Dict[str, Any]) -> None:
    conn.execute(
        "UPDATE skill_invocations SET human_corrected=? WHERE invocation_id=?",
        (bool_to_int(event.get("human_corrected")), event["invocation_id"]),
    )


def rows(conn: sqlite3.Connection, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    return [dict(row) for row in conn.execute(query, params).fetchall()]
