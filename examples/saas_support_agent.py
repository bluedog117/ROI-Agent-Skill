import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill_roi.fixtures import write_saas_support_fixture


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-jsonl", required=True)
    args = parser.parse_args()
    write_saas_support_fixture(Path(args.emit_jsonl))
    print(f"wrote demo events to {args.emit_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
