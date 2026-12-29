# SLO Definitions (Phase 8)

## Scope
These SLOs are user-impact oriented and map directly to Phase 8 alerts and runbooks.

## SLO-1: Run Start Success
- SLI: `successful run starts / total run start attempts`
- Measurement:
  - numerator: `rate(aria_tasks_total{status="started"}[5m])` confirmed by subsequent run lifecycle event
  - denominator: all run start attempts
- Objective: `>= 99.5%` over 28d
- Error budget: `0.5%`
- Alert: early warning if 1h burn rate > 2x budget

## SLO-2: Run Completion Success
- SLI: `rate(aria_tasks_total{status="success"}) / rate(aria_tasks_total{status=~"success|failed"})`
- Objective: `>= 99.0%` over 28d
- Error budget: `1.0%`
- Primary alert: `AriaRunCompletionSLOBurn`

## SLO-3: User-Visible Latency
- SLI: p95 run latency from `aria_task_duration_seconds`
- Objective: `p95 <= 8s` over rolling 1h, and `p95 <= 6s` over 28d median windows
- Alert: `AriaUserLatencyP95High`

## SLO-4: Golden Path Journey
- SLI: successful completion ratio of Phase7 golden fast suite in CI and nightly smoke
- Objective: `>= 99%` in CI gate runs; no deterministic replay drift
- Alerts/Gates:
  - `phase7/golden_suite_fast`
  - `phase7/deterministic_replay_gate`

## Alert Threshold Rationale
- Thresholds are tuned for actionable incidents (symptom-first), not debug noise.
- Ticket-level alerts indicate sustained degradation requiring operator action.
- Page-level alerts indicate direct user impact or critical platform risk.

## Runbook Linking Requirement
Every SLO-linked alert must include:
- dashboard name
- runbook path

This is validated by `scripts/ci/check_phase8_ops_gates.py`.
