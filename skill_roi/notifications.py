import json
from pathlib import Path
from typing import Any, Dict, List

from .recommendations import generate_recommendations


def write_owner_notifications(db_path: Path, out_path: Path) -> List[Dict[str, Any]]:
    payloads: List[Dict[str, Any]] = []
    for rec in generate_recommendations(db_path):
        owner = rec["evidence"].get("owner") or "unassigned"
        if rec["recommendation"] == "assign_owner":
            owner = "platform-governance"
        payloads.append(
            {
                "owner": owner,
                "skill_name": rec["skill_name"],
                "severity": "high" if rec["confidence"] == "high" else "medium",
                "message": f"{rec['skill_name']} -> {rec['recommendation']}: {rec['next_action']}",
                "recommendation": rec,
            }
        )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payloads, ensure_ascii=False, indent=2), encoding="utf-8")
    return payloads
