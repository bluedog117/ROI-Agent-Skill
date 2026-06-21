# GitHub Project Overview: Agent Skill ROI

## Summary

Agent Skill ROI is a local-first audit layer for AI agent systems. It measures whether each skill, tool, workflow, or prompt-backed capability contributes to successful tasks, downstream usage, lower cost, and fewer human corrections.

The project is built around a simple premise: teams should not keep adding agent capabilities without a way to prove which ones work.

## Problem

Modern AI agents often accumulate many capabilities:

- API tools
- Retrieval workflows
- Prompt templates
- Memory lookups
- App actions
- Human handoff flows
- Domain-specific skills

After a while, teams can see that cost is rising and behavior is harder to debug, but they cannot answer basic governance questions:

- Which skills should be removed?
- Which skills are valuable but under-triggered?
- Which skills are expensive and rarely used downstream?
- Which skills require frequent human correction?
- Which skills have no owner?
- Did a new skill version improve success rate or regress it?

Agent Skill ROI turns those questions into measurable audit outputs.

## What This Repository Provides

This repository contains a runnable MVP with:

- Event schema validation
- JSONL replay into SQLite
- Skill-level ROI aggregation
- Five governance leaderboards
- Evidence-backed recommendation generation
- Static HTML dashboard
- Markdown weekly report
- Owner notification JSON payloads
- CI regression gate
- SDK for custom agent instrumentation
- Lightweight adapters for LangChain-style and OpenAI-style tool calls
- Trace bundle export/import
- Raw event retention pruning
- Standard-library HTTP collector
- Dockerfile for private deployment experiments
- `pyproject.toml` package metadata and a `skill-roi` console script
- One-command example verification script

## Core Workflow

```text
Agent runtime
  -> SDK or adapter emits run and skill events
  -> JSONL or collector stores raw events
  -> replay writes normalized SQLite tables
  -> report layer computes ROI metrics
  -> leaderboards identify governance problems
  -> recommendation engine proposes actions
  -> dashboard, weekly report, notifications, and CI gate consume the results
```

## Data Model

The MVP tracks:

- `agent_runs`: one execution attempt for a user task
- `skill_invocations`: one skill/tool/workflow invocation
- `skill_registry`: skill metadata, owner, version, status, and contracts
- `raw_events`: append-only event payloads
- `eval_jobs`: explicit queue for unknown outcomes that need evaluation

Important signals:

- `task_success`
- `skill_success`
- `downstream_used`
- `human_override`
- `human_corrected`
- `latency_ms`
- `cost_usd`
- `failure_tag`

Unknown values are preserved as `null`. They are not converted to `false`.

## Governance Leaderboards

| Leaderboard | Purpose |
|---|---|
| High-call low-success | Find noisy or harmful skills |
| Low-call high-success | Find valuable skills with narrow triggers |
| High-cost low-usage | Find skills that should be cached, lazy-loaded, or prefetched more carefully |
| High human-correction | Find skills that need schema, review, or business rules |
| No owner | Find skills that should be assigned, frozen, or removed |

## Quick Demo

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 -m skill_roi make-fixture fixtures/saas_support_agent.jsonl
python3 -m skill_roi replay fixtures/saas_support_agent.jsonl --db /tmp/roi.sqlite
python3 -m skill_roi leaderboards --db /tmp/roi.sqlite
python3 -m skill_roi recommend --db /tmp/roi.sqlite --out /tmp/recommendations.json
python3 -m skill_roi dashboard --db /tmp/roi.sqlite --out /tmp/skill_roi_dashboard.html
```

Or:

```bash
bash scripts/verify_examples.sh
```

## Example Recommendation

```json
{
  "skill_name": "knowledge_base_answer",
  "skill_version": "1.0.0",
  "recommendation": "freeze_or_split",
  "reason": "high call count with low task success; likely context pollution",
  "confidence": "high",
  "next_action": "freeze broad trigger, split by intent, and add retrieval/filter tests",
  "evidence": {
    "call_count": 120,
    "task_success_rate": 0.38333333333333336,
    "downstream_used_rate": 0.20833333333333334,
    "total_cost_usd": 96.0
  }
}
```

## Why It Is Narrow

This project does not try to replace full observability systems. It does not provide distributed tracing, prompt playgrounds, model monitoring, hosted dashboards, SSO, RBAC, or enterprise storage out of the box.

It focuses on the decision layer that many observability stacks leave to the user:

> Given skill-level evidence, what should the team do next?

## Current Maturity

This is an MVP/reference implementation. It is suitable for:

- Local experiments
- Internal proof-of-concept work
- Generated fixture-based skill evaluation
- CI regression checks
- Demonstrating a skill governance workflow

It is not yet a production SaaS platform.

Before production use, add:

- Authentication
- Access control
- Database migrations
- Durable queueing
- PII redaction policy
- Multi-tenant isolation
- Backup and recovery
- Observability for the collector itself

## Security and Privacy Notes

- Generated sample fixtures are synthetic and are ignored by git.
- Do not ingest raw credentials or sensitive user content.
- Prefer redacted summaries, hashes, source IDs, or ticket IDs.
- Review retention policy before storing production traces.

## Suggested GitHub Topics

- `ai-agents`
- `agent-observability`
- `llmops`
- `evals`
- `agent-evals`
- `developer-tools`
- `sqlite`
- `python`

## Status

Prototype MVP. Standard-library Python. Local-first. Test-covered.

## License

MIT License.
