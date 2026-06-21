import json
from pathlib import Path
from typing import Dict, Iterator

from .storage import connect, ingest_event, init_db


def load_jsonl(path: Path) -> Iterator[Dict]:
    with Path(path).open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid json: {exc}") from exc


def replay_jsonl(path: Path, db_path: Path) -> int:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        init_db(conn)
        count = 0
        for event in load_jsonl(Path(path)):
            ingest_event(conn, event)
            count += 1
        return count
    finally:
        conn.close()
