# Run Debugging Playbook (Phase 8)

## 0. First 5 Minutes: Classification
Classify the incident into one dominant symptom:
1. SLO burn (run completion / latency)
2. Kafka backlog / lag / retry pressure
3. Redis contention / HITL backlog
4. Adapter breaker or sandbox denials
5. Teacher/Judge latency or accept-rate drift
6. DLQ spike / quarantine growth

## 1. Open These Dashboards in Order
1. `ARIA Overview (Golden Signals)`
2. `ARIA Kafka Health`
3. `ARIA Redis & HITL Health`
4. `ARIA Reliability / Replay / Quarantine`
5. `ARIA Teacher/Judge Observability`
6. `ARIA Tool/Adapter Execution & Sandbox`

## 2. Why / Why-Not Triaging
Use run artifacts to answer:
- Why action executed or blocked?
- Why HITL was triggered?
- Why run failed/was quarantined?

Primary fields:
- `reason_code`
- `event_id`, `run_id`, `step_id`
- reliability metadata (`failure_class`, `retry_history`, `error_fingerprint`)

## 3. Deterministic Replay Procedure
1. Pick affected scenario/run trace fixture.
2. Run replay proof:
   - `python -m aria.cli.main eval replay --trace-fixture <fixture> --expected-hash <hash> --out evals/results/replay_proof.json`
3. If mismatch:
   - mark as regression candidate
   - inspect diff artifact from `check_phase7_deterministic_replay.py`

## 4. Quarantine Decision
- Quarantine when repeated failures indicate poison pattern.
- Retry only for transient classes.
- Route unrecoverable to DLQ.

Use:
- `docs/ops/quarantine-and-replay.md`

## 5. DLQ Drill-down and Replay
1. Group by `error_fingerprint` and `reason_code`.
2. Verify side-effect safety/idempotency before replay.
3. Replay in dry-run first, then apply with approval.

## 6. Kill Switch / Safe Stop
- Trigger safe-stop when user-impacting unsafe behavior detected.
- Keep deterministic artifacts and event timeline for postmortem.

## 7. Post-Incident Checklist
- timeline from traces/logs/events
- root cause and mitigations
- test/gate additions
- follow-up owner and due date

Use template:
- `docs/ops/incident-template.md`
