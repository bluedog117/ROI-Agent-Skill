#!/usr/bin/env bash
set -euo pipefail

tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/skill-roi-verify.XXXXXX")"
echo "Using temporary directory: ${tmpdir}"

python3 -m unittest discover -s tests -p 'test_*.py'

python3 -m skill_roi make-fixture "${tmpdir}/saas_support_agent.jsonl"
python3 -m skill_roi make-fixture "${tmpdir}/baseline.jsonl" --kind baseline
python3 -m skill_roi make-fixture "${tmpdir}/candidate_bad.jsonl" --kind candidate_bad

python3 -m skill_roi replay "${tmpdir}/saas_support_agent.jsonl" --db "${tmpdir}/roi.sqlite"
python3 -m skill_roi leaderboards --db "${tmpdir}/roi.sqlite" > "${tmpdir}/leaderboards.json"
python3 -m skill_roi recommend --db "${tmpdir}/roi.sqlite" --out "${tmpdir}/recommendations.json"
python3 -m json.tool "${tmpdir}/recommendations.json" > "${tmpdir}/recommendations.pretty.json"
python3 -m skill_roi weekly-report --db "${tmpdir}/roi.sqlite" --out "${tmpdir}/skill_roi_weekly.md"
python3 -m skill_roi dashboard --db "${tmpdir}/roi.sqlite" --out "${tmpdir}/skill_roi_dashboard.html"
python3 -m skill_roi eval-unknowns --db "${tmpdir}/roi.sqlite" --default-success false
python3 -m skill_roi notify --db "${tmpdir}/roi.sqlite" --out "${tmpdir}/owner_notifications.json"
python3 -m skill_roi export --db "${tmpdir}/roi.sqlite" --out "${tmpdir}/trace_bundle.json" --vendor generic
python3 -m skill_roi import --bundle "${tmpdir}/trace_bundle.json" --db "${tmpdir}/imported.sqlite"
python3 examples/saas_support_agent.py --emit-jsonl "${tmpdir}/demo.jsonl"

set +e
python3 -m skill_roi ci-gate --baseline "${tmpdir}/baseline.jsonl" --candidate "${tmpdir}/candidate_bad.jsonl"
gate_code=$?
set -e

if [[ "${gate_code}" -ne 1 ]]; then
  echo "Expected ci-gate to reject the bad candidate with exit code 1, got ${gate_code}" >&2
  exit 1
fi

test -s "${tmpdir}/leaderboards.json"
test -s "${tmpdir}/recommendations.json"
test -s "${tmpdir}/skill_roi_weekly.md"
test -s "${tmpdir}/skill_roi_dashboard.html"
test -s "${tmpdir}/owner_notifications.json"
test -s "${tmpdir}/trace_bundle.json"
test -s "${tmpdir}/demo.jsonl"

echo "All example verification checks passed."
