# Dashboards (Phase 8)

This document describes Grafana dashboard assets under `observability/dashboards/` and what each one answers during incident triage.

## Dashboard A — ARIA Overview (Golden Signals)
- File: `observability/dashboards/aria-overview-golden-signals.json`
- Answers:
  - Is user-visible success/error/latency currently degraded?
  - Is intervention/regret trend rising?

## Dashboard B — Kafka Health
- File: `observability/dashboards/aria-kafka-health.json`
- Answers:
  - Which topic/group has lag now?
  - Are retry tiers or ordered-barrier pressure increasing?
  - Is DLQ growth tied to a specific reason code?

## Dashboard C — Redis & HITL Health
- File: `observability/dashboards/aria-redis-hitl-health.json`
- Answers:
  - Are Redis latencies/blocked clients causing downstream failures?
  - Is HITL pending backlog growing?

## Dashboard D — Reliability / Replay / Quarantine
- File: `observability/dashboards/aria-reliability-replay-quarantine.json`
- Answers:
  - Are quarantine/replay paths recovering or degrading?
  - Any deterministic replay drift signal?

## Dashboard E — Teacher/Judge Observability
- File: `observability/dashboards/aria-teacher-judge-observability.json`
- Answers:
  - Are teacher/judge call volume, latency, token usage, cost drifting?
  - Is judge accept rate collapsing?

## Dashboard F — Tool/Adapter Execution & Sandbox
- File: `observability/dashboards/aria-tool-adapter-sandbox.json`
- Answers:
  - Which adapters are failing and how?
  - Are breakers stuck open? Are sandbox/policy blocks rising?

## Navigation Order for On-call
1. Overview
2. Kafka + Redis/HITL
3. Reliability/Replay/Quarantine
4. Teacher/Judge
5. Tool/Adapter/Sandbox
