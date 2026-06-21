# Agent Skill ROI

Agent Skill ROI is a lightweight audit layer for measuring which AI agent skills actually help, which ones waste cost, and which ones should be frozen, rewritten, cached, reviewed by humans, or removed.

It is intentionally narrow: this is not another full LLM observability platform. It focuses on one operational question:

> When an agent has many tools, prompts, workflows, memories, and skills, which ones are producing measurable value?

The project runs locally with the Python standard library only. No package installation is required for the default workflow.

If you prefer a normal package install, the repository also includes `pyproject.toml`:

```bash
python3 -m pip install .
skill-roi --help
```

## What It Tracks

Each agent run and skill invocation can record:

| Field | Meaning |
|---|---|
| `task_id` | Stable identifier for the user task |
| `run_id` | One execution attempt for that task |
| `skill_name` | Skill/tool/workflow capability invoked by the agent |
| `skill_version` | Version used for comparison and rollback |
| `trigger_reason` | Why the planner called this skill |
| `input_summary` | Redacted input summary |
| `output_summary` | Redacted output summary |
| `downstream_used` | Whether later steps actually used the output |
| `task_success` | Whether the overall task succeeded |
| `human_override` | Whether a human took over or corrected the run |
| `human_corrected` | Whether a human corrected this skill output |
| `latency_ms` / `cost_usd` | Runtime and cost signals |
| `failure_tag` | Failure category for later analysis |

Unknown values are preserved as `null`. They are not silently counted as failures.

## Core Outputs

The system produces five decision-oriented leaderboards:

| Leaderboard | Decision It Supports |
|---|---|
| High-call low-success skills | Freeze, split, or rewrite noisy skills |
| Low-call high-success skills | Expand triggers for underused valuable skills |
| High-cost low-usage skills | Cache, lazy-load, or add cheaper prefilters |
| High human-correction skills | Add review, schemas, or business rules |
| No-owner skills | Assign an owner, freeze, or remove |

It also generates:

- Evidence-backed recommendations
- Markdown weekly reports
- Static HTML dashboard
- Owner notification payloads
- Trace bundle export/import
- Retention pruning
- CI gate for skill regressions
- SDK and lightweight adapters for custom agents, LangChain-style tools, and OpenAI-style tool calls

## Repository Layout

```text
.
├── Dockerfile
├── LICENSE
├── README.md
├── GITHUB_PROJECT_OVERVIEW.md
├── examples/
│   └── saas_support_agent.py
├── fixtures/
│   └── .gitkeep                  # generated JSONL fixtures are written here
├── skill_roi/
│   ├── __main__.py
│   ├── api.py
│   ├── ci_gate.py
│   ├── dashboard.py
│   ├── eval_runner.py
│   ├── exporters.py
│   ├── fixtures.py
│   ├── integrations.py
│   ├── notifications.py
│   ├── recommendations.py
│   ├── replay.py
│   ├── report.py
│   ├── retention.py
│   ├── schemas.py
│   ├── sdk.py
│   ├── storage.py
│   └── weekly_report.py
└── tests/
```

## Quick Start

```bash
python3 -m unittest discover -s tests -p 'test_*.py'

python3 -m skill_roi make-fixture fixtures/saas_support_agent.jsonl
python3 -m skill_roi replay fixtures/saas_support_agent.jsonl --db /tmp/roi.sqlite
python3 -m skill_roi leaderboards --db /tmp/roi.sqlite
python3 -m skill_roi recommend --db /tmp/roi.sqlite --out /tmp/recommendations.json
python3 -m skill_roi weekly-report --db /tmp/roi.sqlite --out /tmp/skill_roi_weekly.md
python3 -m skill_roi dashboard --db /tmp/roi.sqlite --out /tmp/skill_roi_dashboard.html
```

Or run the full example verification script:

```bash
bash scripts/verify_examples.sh
```

Open the generated dashboard:

```bash
open /tmp/skill_roi_dashboard.html
```

Validate the generated recommendations:

```bash
python3 -m json.tool /tmp/recommendations.json
```

## Full Local Verification Chain

```bash
python3 -m unittest discover -s tests -p 'test_*.py'

python3 -m skill_roi make-fixture fixtures/saas_support_agent.jsonl
python3 -m skill_roi make-fixture fixtures/baseline.jsonl --kind baseline
python3 -m skill_roi make-fixture fixtures/candidate_bad.jsonl --kind candidate_bad

python3 -m skill_roi replay fixtures/saas_support_agent.jsonl --db /tmp/roi.sqlite
python3 -m skill_roi leaderboards --db /tmp/roi.sqlite
python3 -m skill_roi recommend --db /tmp/roi.sqlite --out /tmp/recommendations.json
python3 -m skill_roi weekly-report --db /tmp/roi.sqlite --out /tmp/skill_roi_weekly.md
python3 -m skill_roi dashboard --db /tmp/roi.sqlite --out /tmp/skill_roi_dashboard.html
python3 -m skill_roi eval-unknowns --db /tmp/roi.sqlite --default-success false
python3 -m skill_roi notify --db /tmp/roi.sqlite --out /tmp/owner_notifications.json
python3 -m skill_roi export --db /tmp/roi.sqlite --out /tmp/trace_bundle.json --vendor generic
python3 -m skill_roi import --bundle /tmp/trace_bundle.json --db /tmp/imported.sqlite
```

The same chain is available as:

```bash
bash scripts/verify_examples.sh
```

The CI gate intentionally fails for the bundled bad candidate fixture:

```bash
python3 -m skill_roi ci-gate --baseline fixtures/baseline.jsonl --candidate fixtures/candidate_bad.jsonl
```

Expected result:

```json
{
  "passed": false,
  "reason": "cost_per_success_regression_and_success_drop"
}
```

That non-zero exit is correct: the candidate has lower success and higher cost per success.

## SDK Example

```python
from pathlib import Path
from skill_roi.sdk import SkillROIClient

client = SkillROIClient(jsonl_path=Path("/tmp/events.jsonl"))

run_id = client.start_run(
    task_id="ticket-123",
    task_type="support",
    task_summary="customer asks about a refund",
)

with client.track_skill(
    task_id="ticket-123",
    run_id=run_id,
    skill_name="refund_explanation",
    skill_version="1.0.0",
    trigger_reason="customer asked for a refund explanation",
    input_summary="redacted refund context",
    owner="refund-team",
) as invocation:
    invocation.set_output(
        output_summary="drafted refund explanation",
        downstream_used=True,
        skill_success=True,
        cost_usd=0.03,
        human_corrected=True,
    )

client.end_run(
    run_id=run_id,
    task_id="ticket-123",
    task_success=True,
    human_override=True,
    total_cost_usd=0.03,
)
```

Then replay the captured events:

```bash
python3 -m skill_roi replay /tmp/events.jsonl --db /tmp/roi.sqlite
```

## Collector API

Start the local collector:

```bash
python3 -m skill_roi serve --db /tmp/collector.sqlite --port 8787
```

Send an event:

```bash
curl -sS -X POST http://127.0.0.1:8787/v1/runs/start \
  -H 'content-type: application/json' \
  -d '{
    "event_type": "run_start",
    "task_id": "task-1",
    "run_id": "run-1",
    "task_type": "support",
    "task_summary": "redacted user request"
  }'
```

Invalid events return HTTP 422 with a schema error.

## Design Principles

- Preserve unknown values instead of pretending they are failures.
- Store summaries and hashes, not raw sensitive user data.
- Treat recommendations without evidence as invalid.
- Use CI gates to prevent skill regressions from shipping.
- Keep the MVP narrow: skill-level ROI and governance, not a general observability suite.

## Public Data Hygiene

Generated fixtures are synthetic. They contain no real customer data, credentials, personal local paths, or production traces. JSONL fixture outputs are ignored by git and can be regenerated with `python3 -m skill_roi make-fixture ...`.

The local operator manual is intentionally ignored by `.gitignore` and is not required for the public package.

## License

MIT License. See [LICENSE](LICENSE).
