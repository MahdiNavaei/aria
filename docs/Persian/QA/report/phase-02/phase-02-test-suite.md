# Phase 02 - Test Suite and Execution Evidence

## 1) Deterministic Execution Policy

Applied rules in this phase:
- no external network dependency introduced
- bounded waits in integration tests (explicit deadlines)
- no arbitrary sleep-only assertions for correctness
- fail-before-fix and pass-after-fix evidence preserved

## 2) Commands (Executed)

Context/artifact generation:
1. `python scripts/qa_phase2_context_load.py --repo-root . --docs-root Docs/Persian --qa-report-root Docs/Persian/QA/report --out-dir docs/Persian/QA/report/phase-02/artifacts/phase-02/logs`
2. `python scripts/qa_phase2_collect_artifacts.py --repo-root . --out-root docs/Persian/QA/report/phase-02/artifacts/phase-02 --phase1-fingerprints-dir Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints`

Core phase-02 suites:
3. `python -m pytest tests/unit/qa_phase2 tests/unit/adapters/test_kafka_event_bus.py tests/unit/adapters/test_redis_key_taxonomy_lint.py tests/unit/adapters/test_state_store_hitl_atomic.py tests/unit/api/test_websocket_correlation_parity.py -q`
4. `python -m pytest tests/integration/qa_phase2/test_phase02_consistency_triplets.py tests/integration/test_kafka_envelope_roundtrip.py tests/integration/test_kafka_invalid_envelope_rejected.py tests/integration/test_kafka_trace_context_policy.py tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py tests/integration/test_event_bus.py -q`
5. `python -m pytest tests/integration/test_state_store.py tests/integration/test_redis_key_taxonomy_ttl_enforcement.py tests/integration/test_hitl_timeout_cas_with_response_race.py tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_websocket.py -q`

Extended reliability evidence:
6. `python -m pytest tests/integration/test_phase3_retry_stream_vs_dlq.py tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py tests/integration/test_slice_dlq_replay_no_double_effect.py -q`
7. `python -m pytest tests/unit/core/reliability/test_dlq_router.py -q`
8. `python scripts/ci/check_topic_ownership.py --repo-root .`
9. `python -m pytest tests/integration/test_lock_crash_restart_semantics.py -q`
10. `python -m pytest tests/integration/test_recovery_sweep_bounded.py -q`
11. `python scripts/qa_phase2_collect_artifacts.py --repo-root . --out-root docs/Persian/QA/report/phase-02/artifacts/phase-02 --phase1-fingerprints-dir Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints` (comparator v2 regeneration)
12. `python -m pytest tests/unit/qa_phase2/test_phase02_artifact_scripts.py -q` (post-v2)
13. `python -m pytest tests/integration/qa_phase2/test_phase02_consistency_triplets.py -q` (post-v2)

## 3) Results Table

| Command Group | Result | Evidence Log |
|---|---|---|
| Context load | PASS | `phase02_context_reload.log` |
| Artifact regeneration | PASS | `phase02_artifact_regen.log` |
| Unit core phase-02 matrix | `16 passed` | `phase02_suite_unit.log` |
| Kafka integration matrix | `9 passed` | `phase02_suite_integration_kafka.log` |
| Redis+WS integration matrix | `26 passed` | `phase02_suite_integration_redis_ws.log` |
| DLQ integrated matrix (post-fix rerun) | `3 passed` | `phase02_suite_integration_kafka_dlq_rerun.log` |
| DLQ unit contract tests | `3 passed` | `phase02_suite_unit_dlq.log` |
| Topic ownership check | `pass: true` | `phase02_topic_ownership.log` |
| Lock crash/restart semantics | `1 passed` | `phase02_lock_crash_restart_semantics.log` |
| Recovery sweep bounded | `1 passed` | `phase02_recovery_sweep_bounded.log` |
| Comparator v2 regeneration | PASS | `phase02_artifact_regen_v2.log` |
| Comparator v2 unit verification | `2 passed` | `phase02_suite_unit_qa_phase2_v2.log` |
| Comparator v2 integration verification | `1 passed` | `phase02_suite_integration_qa_phase2_v2.log` |

## 4) Fail-Before / Pass-After Records

### P2-001 (taxonomy drift)

- Before: `phase02_unit_fabric.log` (`1 failed`, missing `retry` family)
- After: `phase02_unit_fabric_rerun.log` (`16 passed`), `phase02_check_redis_taxonomy.log` (`pass: true`)

### P2-002 (DLQ batch flake)

- Before: `phase02_suite_integration_kafka_dlq.log` (`1 failed`)
- After: `phase02_suite_integration_kafka_dlq_rerun.log` (`3 passed`)

## 5) Added Phase-02 Specific Tests

Unit:
- `tests/unit/qa_phase2/test_phase02_artifact_scripts.py`

Integration:
- `tests/integration/qa_phase2/test_phase02_consistency_triplets.py`

Purpose:
- verify deterministic artifact generation and required files
- verify cross-system triplet consistency assertions (`overall_match=true`, including reason/timestamp checks)

## 6) Machine-Readable Suite Ledger

- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_rerun_summary.json`
  - contains per-log pass flags
  - contains artifact SHA256 hashes
  - includes before/after log status for `P2-002`
  - includes comparator-v2 consistency metadata (`consistency_timestamp_tolerance_ms`)
