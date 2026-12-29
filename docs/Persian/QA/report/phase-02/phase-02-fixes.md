# Phase 02 - Fixes Log

## 1) Summary

This file records all Phase-02 findings that required action, with before/after evidence and regression proof.

Fix policy applied:
- minimal additive changes
- no safety/HITL gate weakening
- deterministic regression tests

## 2) Issue List

### P2-001 - Redis key taxonomy drift (`retry` family missing)

- Severity: HIGH
- Status: Resolved

#### Reproduction (Before)

Command (from failing run):
- `python -m pytest tests/unit/qa_phase2 tests/unit/adapters/test_kafka_event_bus.py tests/unit/adapters/test_redis_key_taxonomy_lint.py tests/unit/adapters/test_state_store_hitl_atomic.py tests/unit/api/test_websocket_correlation_parity.py -q`

Before evidence:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_unit_fabric.log`
- Failure payload included:
  - `missing_from_taxonomy: ["retry"]`
  - `pass: false`

#### Fix Applied

- Updated `contracts/redis/key_taxonomy.yml` to include:
  - `key_family: retry`
  - `prefix: aria:retry`
  - owner/ttl/retention metadata

Reasoning:
- Runtime uses retry key family in `src/aria/adapters/redis/state_store.py:107` and ordered-retry methods.
- Contract must declare every used/config family.

#### Regression / After Evidence

- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_redis_taxonomy_fix.log` (`2 passed`)
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_check_redis_taxonomy.log` (`pass: true`)
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_unit_fabric_rerun.log` (`16 passed`)

Files changed:
- `contracts/redis/key_taxonomy.yml`

Risk assessment:
- Low. Contract-only alignment fix; no runtime behavior change.

---

### P2-002 - DLQ batch test nondeterminism from shared circuit-breaker state

- Severity: MEDIUM
- Status: Resolved

#### Reproduction (Before)

Batch command:
- `python -m pytest tests/integration/test_phase3_retry_stream_vs_dlq.py tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py tests/integration/test_slice_dlq_replay_no_double_effect.py -q`

Before evidence:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_kafka_dlq.log`
- Observed failure:
  - `test_slice_dlq_replay_no_double_effect`
  - assertion `state["effects"] == 1` failed (`0 == 1`)

#### Fix Applied

- Added explicit circuit-breaker state reset at test start:
  - `tests/integration/test_slice_dlq_replay_no_double_effect.py`
  - inserted `_breakers.clear()`.

Reasoning:
- Prevent cross-test global-state leakage.
- Keep runtime untouched; enforce deterministic test precondition.

#### Regression / After Evidence

- Isolated check: `phase02_slice_dlq_isolated.log` (`1 passed`)
- Batch rerun: `phase02_suite_integration_kafka_dlq_rerun.log` (`3 passed`)

Files changed:
- `tests/integration/test_slice_dlq_replay_no_double_effect.py`

Risk assessment:
- Very low. Test-only deterministic hardening.

## 3) Full File List Changed for Phase-02 Upgrade Execution

- `scripts/qa_phase2_context_load.py` (new): mandatory context-load evidence generator.
- `scripts/qa_phase2_collect_artifacts.py` (new): Kafka/Redis/WS/consistency artifact generator.
- `tests/unit/qa_phase2/test_phase02_artifact_scripts.py` (new): artifact script regression tests.
- `tests/integration/qa_phase2/test_phase02_consistency_triplets.py` (new): C1 triplet consistency regression.
- `contracts/redis/key_taxonomy.yml` (updated): added missing `retry` family contract.
- `tests/integration/test_slice_dlq_replay_no_double_effect.py` (updated): deterministic breaker reset.
- `AGENTS.md` (updated): progress ledger checkpoints.

## 4) Compatibility Statement

- No breaking runtime API changes introduced in Phase-02 fixes.
- No safety/HITL gate weakened.
- All changes are backward-compatible and additive.
