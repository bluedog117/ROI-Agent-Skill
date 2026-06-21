import argparse
import json
import sys
from pathlib import Path

from .api import run_server
from .ci_gate import compare_fixtures
from .dashboard import write_dashboard
from .eval_runner import evaluate_unknown_runs
from .exporters import export_trace_bundle, import_trace_bundle
from .fixtures import write_baseline_fixture, write_candidate_bad_fixture, write_saas_support_fixture
from .notifications import write_owner_notifications
from .recommendations import write_recommendations
from .replay import replay_jsonl
from .report import get_leaderboards
from .retention import prune_raw_events
from .weekly_report import write_weekly_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="skill_roi")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("make-fixture")
    p.add_argument("out")
    p.add_argument("--kind", choices=["saas", "baseline", "candidate_bad"], default="saas")

    p = sub.add_parser("replay")
    p.add_argument("jsonl")
    p.add_argument("--db", required=True)

    p = sub.add_parser("leaderboards")
    p.add_argument("--db", required=True)

    p = sub.add_parser("recommend")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("weekly-report")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("dashboard")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("eval-unknowns")
    p.add_argument("--db", required=True)
    p.add_argument("--default-success", choices=["true", "false"], default="false")

    p = sub.add_parser("notify")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("export")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--vendor", default="generic")

    p = sub.add_parser("import")
    p.add_argument("--bundle", required=True)
    p.add_argument("--db", required=True)

    p = sub.add_parser("retention-prune")
    p.add_argument("--db", required=True)
    p.add_argument("--keep-days", type=int, required=True)
    p.add_argument("--now", required=True)

    p = sub.add_parser("ci-gate")
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)

    p = sub.add_parser("serve")
    p.add_argument("--db", required=True)
    p.add_argument("--port", type=int, default=8787)

    args = parser.parse_args(argv)
    if args.cmd == "make-fixture":
        if args.kind == "saas":
            write_saas_support_fixture(Path(args.out))
        elif args.kind == "baseline":
            write_baseline_fixture(Path(args.out))
        else:
            write_candidate_bad_fixture(Path(args.out))
        return 0
    if args.cmd == "replay":
        count = replay_jsonl(Path(args.jsonl), Path(args.db))
        print(f"replayed {count} events into {args.db}")
        return 0
    if args.cmd == "leaderboards":
        print(json.dumps(get_leaderboards(Path(args.db)), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "recommend":
        recs = write_recommendations(Path(args.db), Path(args.out))
        print(f"wrote {len(recs)} recommendations to {args.out}")
        return 0
    if args.cmd == "weekly-report":
        write_weekly_report(Path(args.db), Path(args.out))
        print(f"wrote weekly report to {args.out}")
        return 0
    if args.cmd == "dashboard":
        write_dashboard(Path(args.db), Path(args.out))
        print(f"wrote dashboard to {args.out}")
        return 0
    if args.cmd == "eval-unknowns":
        count = evaluate_unknown_runs(Path(args.db), default_success=args.default_success == "true")
        print(f"evaluated {count} unknown runs")
        return 0
    if args.cmd == "notify":
        payloads = write_owner_notifications(Path(args.db), Path(args.out))
        print(f"wrote {len(payloads)} notifications to {args.out}")
        return 0
    if args.cmd == "export":
        export_trace_bundle(Path(args.db), Path(args.out), vendor=args.vendor)
        print(f"wrote trace bundle to {args.out}")
        return 0
    if args.cmd == "import":
        count = import_trace_bundle(Path(args.bundle), Path(args.db))
        print(f"imported {count} events into {args.db}")
        return 0
    if args.cmd == "retention-prune":
        removed = prune_raw_events(Path(args.db), keep_days=args.keep_days, now=args.now)
        print(f"removed {removed} raw events")
        return 0
    if args.cmd == "ci-gate":
        result = compare_fixtures(Path(args.baseline), Path(args.candidate))
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        return 0 if result.passed else 1
    if args.cmd == "serve":
        run_server(Path(args.db), args.port)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
