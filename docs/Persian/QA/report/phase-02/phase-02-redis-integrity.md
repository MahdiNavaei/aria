# Phase 02 - Redis Integrity

## 1) Evidence Inputs

Redis artifacts:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/redis/persistence/redis_runtime_config.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/redis/ttl/redis_ttl_policy.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/redis/key-snapshots/redis_key_taxonomy_contract.json`
- Hash ledger: `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_rerun_summary.json`

Redis test logs:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_unit.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_redis_ws.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_lock_crash_restart_semantics.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_recovery_sweep_bounded.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_check_redis_taxonomy.log`

## 2) Runtime Policy Baseline

Observed runtime config (`redis_runtime_config.json`):
- Host/port/db: `localhost:6379/0`
- Retry policy: `retry_max_attempts=3`, bounded backoff + jitter
- Lock retry profile: dedicated lock renew retry settings
- Recovery sweep limit: `200`
- TTL defaults:
  - `session_state=86400`
  - `working_memory=14400`
  - `cache=3600`
  - `llm_cache=900`

Relevant implementation paths:
- Prefix/TTL defaults: `src/aria/adapters/redis/state_store.py:98`
- Session state storage (SETEX): `src/aria/adapters/redis/state_store.py:290`
- Lease/fencing lock model: `src/aria/adapters/redis/state_store.py:451`
- Transition CAS: `src/aria/adapters/redis/state_store.py:1264`
- Recovery sweep: `src/aria/adapters/redis/state_store.py:1387`

## 3) Redis Integrity Test Matrix

| Test / Check | Result | Evidence |
|---|---|---|
| Taxonomy lint and coverage | PASS | `phase02_check_redis_taxonomy.log` (`pass: true`) |
| TTL policy consistency | PASS | `tests/integration/test_redis_key_taxonomy_ttl_enforcement.py`; `phase02_suite_integration_redis_ws.log` |
| HITL atomic expiration / request-id mismatch / lock semantics | PASS | `tests/unit/adapters/test_state_store_hitl_atomic.py`; `phase02_suite_unit.log` |
| Timeout vs human response race (single winner) | PASS | `tests/integration/test_hitl_timeout_cas_with_response_race.py`; `phase02_suite_integration_redis_ws.log` |
| Multi-worker timeout leader: single expiration emit | PASS | `tests/integration/test_hitl_timeout_multi_worker.py`; `phase02_suite_integration_redis_ws.log` |
| Lock crash/restart semantics | PASS | `tests/integration/test_lock_crash_restart_semantics.py`; `phase02_lock_crash_restart_semantics.log` |
| Bounded stale-index recovery sweep | PASS | `tests/integration/test_recovery_sweep_bounded.py`; `phase02_recovery_sweep_bounded.log` |

## 4) Redis Invariants (R1..R4)

| Invariant | Result | Evidence |
|---|---|---|
| R1 No orphan keys after run completion beyond retention policy | PASS | Atomic cleanup of HITL pending sets/zsets in `state_store.py`; `test_hitl_expire_if_pending_concurrent_single_winner` asserts pending count drops to `0`; bounded cleanup proof in `phase02_recovery_sweep_bounded.log` |
| R2 No TTL race causing silent corruption | PASS | CAS/transition and race tests: `test_timeout_and_human_response_race_resolves_once` with exactly one winner; no silent dual-write |
| R3 No stuck HITL (pending always resolves deterministically) | PASS | Multi-worker leader test emits exactly one expiration and marks state `expired` (`phase02_suite_integration_redis_ws.log`) |
| R4 Restart persistence correctness per policy | PASS | Session persistence uses `SETEX`; restart/crash semantics validated in `phase02_lock_crash_restart_semantics.log`; fallback behavior defined in `get_state_store()` (`state_store.py:2171`) |

## 5) Findings and Fixes in this Workstream

- `P2-001` (HIGH): Redis taxonomy contract missing `retry` family while runtime used `aria:retry` keys.
  - Before: `phase02_unit_fabric.log` failure showed `missing_from_taxonomy=["retry"]`.
  - Fix: added `retry` family in `contracts/redis/key_taxonomy.yml`.
  - After: `phase02_check_redis_taxonomy.log` pass + `phase02_unit_fabric_rerun.log` pass.

## 6) Recommendations (Non-Blocking)

1. Add explicit orphan-budget metric (`max_orphan_keys_per_run=0`) in CI output JSON for immediate drift detection.
2. Add nightly Redis restart drill that emits machine-readable recovery latency and sweep counters.

## 7) Verdict

Redis integrity result: **PASS**.
All mandatory Redis invariants `R1..R4` are satisfied with deterministic tests and contract/runtime evidence.
