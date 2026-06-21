import json
from pathlib import Path
from typing import Optional

from .storage import connect, init_db


def evaluate_unknown_runs(db_path: Path, default_success: Optional[bool] = False) -> int:
    conn = connect(Path(db_path))
    try:
        init_db(conn)
        rows = conn.execute(
            "SELECT run_id FROM agent_runs WHERE task_success IS NULL"
        ).fetchall()
        for row in rows:
            result = {"task_success": default_success, "method": "default_rule"}
            conn.execute(
                "INSERT INTO eval_jobs(run_id, status, result) VALUES (?, ?, ?)",
                (row["run_id"], "completed", json.dumps(result, sort_keys=True)),
            )
            conn.execute(
                "UPDATE agent_runs SET task_success=? WHERE run_id=?",
                (1 if default_success else 0, row["run_id"]),
            )
        conn.commit()
        return len(rows)
    finally:
        conn.close()
