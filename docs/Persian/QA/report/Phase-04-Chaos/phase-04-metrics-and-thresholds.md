# Phase 04 Metrics and Thresholds

## Gate Definitions
- BLOCKER:
  - stuck_run_count > 0
  - orphan_decision_count > 0
  - duplicate_execution_count > 0
  - missing_terminal_emit_count > 0
  - determinism mismatch (`suite_hash_match=false`)
- HIGH:
  - ws_recovery_returncode != 0
  - kafka_recovery_returncode != 0
  - redis_recovery_returncode != 0

## Run-1 Observed Metrics
Source: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/metrics/metrics.json`
- run_total: 65
- completion_rate: 1.0
- stuck_run_count: 0
- orphan_decision_count: 0
- duplicate_execution_count: 0
- missing_terminal_emit_count: 0
- kafka_recovery_returncode: 0
- redis_recovery_returncode: 0
- ws_recovery_returncode: 0
- redis_key_count_by_prefix:
  - hitl: 11
  - idempotency: 65
- mcp_zombie_count: 0

## Run-2 Observed Metrics
Source: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/metrics/metrics.json`
- run_total: 65
- completion_rate: 1.0
- stuck_run_count: 0
- orphan_decision_count: 0
- duplicate_execution_count: 0
- missing_terminal_emit_count: 0
- kafka_recovery_returncode: 0
- redis_recovery_returncode: 0
- ws_recovery_returncode: 0
- redis_key_count_by_prefix:
  - hitl: 11
  - idempotency: 65
- mcp_zombie_count: 0

## Threshold Verdict
- BLOCKER gates: PASS
- HIGH gates: PASS
- Resource stability gate (this harness profile): PASS
