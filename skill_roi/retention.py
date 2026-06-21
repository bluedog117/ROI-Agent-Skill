from datetime import datetime, timedelta
from pathlib import Path

from .storage import connect, init_db


def prune_raw_events(db_path: Path, keep_days: int, now: str) -> int:
    now_dt = datetime.fromisoformat(now)
    cutoff = (now_dt - timedelta(days=keep_days)).isoformat()
    conn = connect(Path(db_path))
    try:
        init_db(conn)
        before = conn.execute("SELECT count(*) FROM raw_events").fetchone()[0]
        conn.execute("DELETE FROM raw_events WHERE created_at < ?", (cutoff,))
        after = conn.execute("SELECT count(*) FROM raw_events").fetchone()[0]
        conn.commit()
        return before - after
    finally:
        conn.close()
