import json
from pathlib import Path
from typing import Any, Dict, List

from .storage import connect, ingest_event, init_db


def export_trace_bundle(db_path: Path, out_path: Path, vendor: str = "generic") -> Path:
    conn = connect(Path(db_path))
    try:
        events = [
            json.loads(row["payload"])
            for row in conn.execute("SELECT payload FROM raw_events ORDER BY id").fetchall()
        ]
    finally:
        conn.close()
    bundle = {"vendor": vendor, "schema": "skill_roi_trace_bundle_v1", "events": events}
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def import_trace_bundle(bundle_path: Path, db_path: Path) -> int:
    bundle = json.loads(Path(bundle_path).read_text(encoding="utf-8"))
    events: List[Dict[str, Any]] = bundle.get("events", [])
    conn = connect(Path(db_path))
    try:
        init_db(conn)
        count = 0
        for event in events:
            ingest_event(conn, event)
            count += 1
        return count
    finally:
        conn.close()
