from pathlib import Path
from typing import Any, Dict, Iterable, List

from .recommendations import generate_recommendations
from .report import get_leaderboards, get_skill_roi_rows


BOARD_LABELS = {
    "high_call_low_success": "高调用低成功",
    "low_call_high_success": "低调用高成功",
    "high_cost_low_usage": "高成本低使用",
    "high_human_correction": "高频人工修正",
    "no_owner": "无 owner",
}


def fmt_rate(value: Any) -> str:
    if value is None:
        return "unknown"
    return f"{value:.1%}"


def write_weekly_report(db_path: Path, out_path: Path) -> Path:
    boards = get_leaderboards(db_path)
    recs = generate_recommendations(db_path)
    rows = get_skill_roi_rows(db_path)
    lines: List[str] = [
        "# Skill ROI Weekly Report",
        "",
        "## 榜单",
    ]
    for key, label in BOARD_LABELS.items():
        lines.extend(["", f"### {label}", "", "| skill | calls | success | downstream | cost |", "|---|---:|---:|---:|---:|"])
        for row in boards[key]:
            lines.append(
                f"| {row['skill_name']} | {row['call_count']} | {fmt_rate(row['task_success_rate'])} | "
                f"{fmt_rate(row['downstream_used_rate'])} | {row['total_cost_usd']:.2f} |"
            )
        if not boards[key]:
            lines.append("| none | 0 | - | - | 0 |")
    lines.extend(["", "## Top recommendations", ""])
    for rec in recs[:10]:
        lines.append(f"- `{rec['skill_name']}`: {rec['recommendation']} - {rec['next_action']}")
    lines.extend(["", "## 数据质量告警", ""])
    for row in rows:
        if row["unknown_task_success_count"] or row["unknown_downstream_used_count"]:
            lines.append(
                f"- `{row['skill_name']}` unknown_task_success={row['unknown_task_success_count']} "
                f"unknown_downstream_used={row['unknown_downstream_used_count']}"
            )
    if lines[-1] == "## 数据质量告警":
        lines.append("- no data quality warnings")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
