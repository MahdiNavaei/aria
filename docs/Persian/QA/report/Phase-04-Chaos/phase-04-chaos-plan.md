# Phase 04 Chaos Plan

## Execution Mode
- Mode: local deterministic harness
- Service control mode: `simulated`
- Reason: enforce safe-failure behavior and deterministic replay without risky infra mutations in this run context.

## Suite Config
- Seed: `4040`
- Run count target:
  - Scenario A: 30 sequential respond-only
  - Scenario B: 20 concurrent mixed
  - Scenario C: 10 simultaneous HITL
  - Scenario D..H: targeted fault-injection runs
- Actual total run records per suite: `65`
  - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/fingerprints/index.json`

## Kill-Switch / Hard Stop
- Stop orchestrator process:
  - `Stop-Process -Name python -Force` (operator emergency stop)
- Abort current run safely:
  - terminate `scripts/qa_phase4_chaos_orchestrator.py` process
- Restore state:
  - no external restart performed in this mode, so no container rollback step required
  - rerun comparator to verify artifacts are still consistent

## Safety Guardrails
- No real-tenant data or external credentials were used.
- No direct destructive command execution on Kafka/Redis hosts.
- Faults are injected via deterministic harness + tested code paths.

## Planned Pass/Fail Gates
- stuck runs = 0
- orphan HITL decisions = 0
- duplicate execution = 0
- missing terminal emit = 0
- run-1 suite hash == run-2 suite hash
- scenario test commands return code 0 for D..H fault probes
