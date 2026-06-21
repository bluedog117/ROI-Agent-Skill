import html
from pathlib import Path
from typing import Any

from .recommendations import generate_recommendations
from .report import get_leaderboards, get_skill_roi_rows


def _rate(value: Any) -> str:
    if value is None:
        return "unknown"
    return f"{float(value):.1%}"


def write_dashboard(db_path: Path, out_path: Path) -> Path:
    rows = get_skill_roi_rows(db_path)
    boards = get_leaderboards(db_path)
    recs = generate_recommendations(db_path)
    parts = [
        "<!doctype html>",
        "<html lang=\"zh-CN\"><head><meta charset=\"utf-8\"><title>Skill ROI Dashboard</title>",
        "<style>body{font-family:Arial,sans-serif;margin:24px}table{border-collapse:collapse;width:100%;margin:12px 0}td,th{border:1px solid #ccc;padding:6px;text-align:left}.bad{color:#a00}.good{color:#060}</style>",
        "</head><body>",
        "<h1>Skill ROI Dashboard</h1>",
        "<h2>Skill ROI 总览</h2>",
        "<table><tr><th>skill</th><th>version</th><th>owner</th><th>calls</th><th>success</th><th>downstream</th><th>cost</th></tr>",
    ]
    for row in rows:
        parts.append(
            "<tr>"
            f"<td>{html.escape(row['skill_name'])}</td>"
            f"<td>{html.escape(row['skill_version'])}</td>"
            f"<td>{html.escape(row['owner'])}</td>"
            f"<td>{row['call_count']}</td>"
            f"<td>{_rate(row['task_success_rate'])}</td>"
            f"<td>{_rate(row['downstream_used_rate'])}</td>"
            f"<td>{row['total_cost_usd']:.2f}</td>"
            "</tr>"
        )
    parts.append("</table>")
    for key, label in {
        "high_call_low_success": "高调用低成功",
        "low_call_high_success": "低调用高成功",
        "high_cost_low_usage": "高成本低使用",
        "high_human_correction": "高频人工修正",
        "no_owner": "无 owner",
    }.items():
        parts.append(f"<h2>{label}</h2><ul>")
        for row in boards[key]:
            parts.append(f"<li>{html.escape(row['skill_name'])}: calls={row['call_count']} cost={row['total_cost_usd']:.2f}</li>")
        parts.append("</ul>")
    parts.append("<h2>Recommendations</h2><ul>")
    for rec in recs:
        parts.append(f"<li>{html.escape(rec['skill_name'])}: {html.escape(rec['recommendation'])} - {html.escape(rec['next_action'])}</li>")
    parts.append("</ul></body></html>")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(parts), encoding="utf-8")
    return out_path
