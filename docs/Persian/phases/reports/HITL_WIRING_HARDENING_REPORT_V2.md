# HITL Wiring Hardening Report V2

## 1) Executive Summary
This V2 pass closes the remaining high-risk gaps in HITL timeout wiring and Redis store behavior for multi-worker production environments.

Hardening completed:
- Prefix-aware HITL pending indices (set/zset) with optional legacy-read migration mode.
- Leader election timing guard (`renew < ttl/2` equivalent for integer scheduling) with production fail-fast and development auto-correct.
- Renewal jitter applied to leader renew schedule to reduce synchronized flapping.
- Single authoritative `submit_hitl_response` guard enforced by static test.
- Redis server time adopted as preferred timeout clock source.
- Bounded, config-driven Redis retry policy with low-retry profile for lock renew paths.
- Worker telemetry counters added and included in structured worker logs.

Validation completed:
- Unit/targeted: `49 passed`
- Integration/targeted: `6 passed`
- E2E-ish: `1 passed`
- Dedicated worker sanity CLI: exit `0`

---

## 2) What Was Risky Before and What Changed

### R1 (P0) Hardcoded pending keys
Risk before:
- HITL pending keys used hardcoded values (`aria:hitl:pending*`) and could ignore environment/tenant key prefixing.

Change:
- Added prefix-aware helpers in `StateStore`:
  - `_key_hitl_pending_set()`
  - `_key_hitl_pending_zset()`
  - `_iter_hitl_pending_set_keys()`
  - `_iter_hitl_pending_zset_keys()`
- Added optional migration read mode:
  - `redis.hitl_pending_legacy_fallback` (default `False`)
- Added legacy alias cleanup for CAS transitions:
  - `_cleanup_hitl_pending_legacy_aliases(session_id)`

Result:
- Pending indices now follow configured prefixes and isolate across environments.
- Legacy read fallback is explicit and opt-in.

### R2 (P0) Leader flapping / renew timing safety
Risk before:
- Renew interval could be too close to lock TTL, causing leadership churn under scheduler jitter.

Change:
- `_build_runtime_config()` now validates and normalizes leader timing:
  - Production: invalid ratio raises `RuntimeError`.
  - Non-production: auto-correct + warning.
- Renew jitter added:
  - `leader_renew_jitter_ratio` config field
  - `_schedule_next_renew()` randomizes next renew checkpoint.
- On renew loss:
  - `HITL_TIMEOUT_WORKER_LEADER_LOST` is logged
  - Worker exits leadership for that cycle and does not process expirations.

### R3 (P0) Authoritative `submit_hitl_response`
Risk before:
- Future drift could accidentally introduce duplicate response handlers.

Change:
- Enforced via static guards:
  - exactly one `submit_hitl_response` definition
  - CAS path appears before lock fallback path
- Runtime behavior remains:
  - CAS-first (`hitl_respond_if_waiting`)
  - lock fallback only when CAS method not available

### R4 (P1) Clock skew risk
Choice:
- Option A implemented: Redis server time.

Change:
- Added `StateStore.get_server_time()` using Redis `TIME`.
- Worker uses `store.get_server_time()` when available via `_resolve_now_ts()`, otherwise falls back to local clock.

### R5 (P1) Retry policy tuning
Risk before:
- Retry behavior was fixed and not explicit per operation type.

Change:
- Added config-driven retry controls in `RedisConfig`:
  - default profile: `retry_*`
  - lock-renew profile: `lock_retry_*`
- `_execute()` now resolves bounded retry policy per `retry_profile`.
- Lock methods use `retry_profile="lock_renew"` for fast-fail behavior.

### R6 (P1) Telemetry counters and event observability
Change:
- Worker counters added:
  - `expired_count`
  - `skipped_count`
  - `expire_error_count`
  - `lock_renew_fail_count`
  - `leader_gauge`
- Included in `_log_worker_event(...)` payload.
- Existing event codes retained and used:
  - `HITL_TIMEOUT_WORKER_STARTED`
  - `HITL_TIMEOUT_WORKER_LEADER_ELECTED`
  - `HITL_TIMEOUT_WORKER_LEADER_LOST`
  - `HITL_EXPIRED`
  - `HITL_EXPIRE_SKIPPED_ALREADY_RESOLVED`
  - `HITL_EXPIRE_ERROR`

---

## 3) Architecture Updates

### 3.1 Prefix-aware HITL keying
Code:
- `src/aria/adapters/redis/state_store.py`
  - `_key_hitl_pending_set`
  - `_key_hitl_pending_zset`
  - `_iter_hitl_pending_set_keys`
  - `_iter_hitl_pending_zset_keys`
  - `_cleanup_hitl_pending_legacy_aliases`

Behavior:
- Writes target active prefix keys.
- Optional legacy reads allow controlled migration.
- CAS transitions clean stale legacy aliases when fallback is enabled.

### 3.2 Leader timing and renew jitter
Code:
- `src/aria/hitl/timeout_worker.py`
  - `_build_runtime_config`
  - `_schedule_next_renew`
  - `_acquire_or_renew_leader`

Behavior:
- Timing guard prevents unsafe renew/ttl ratio.
- Jittered renew schedule reduces synchronized lock operations.

### 3.3 CAS semantics and authoritative HITL response path
Code:
- `src/aria/adapters/redis/state_store.py`
  - `hitl_expire_if_pending`
  - `hitl_respond_if_waiting`
- `src/aria/core/brain/nodes/hitl.py`
  - `submit_hitl_response` (single authoritative definition)

### 3.4 Time source choice
Code:
- `src/aria/adapters/redis/state_store.py` -> `get_server_time`
- `src/aria/hitl/timeout_worker.py` -> `_resolve_now_ts`

### 3.5 Retry policy
Code:
- `src/aria/config/redis.py` new retry fields
- `src/aria/config/settings.py` env overrides for retry fields
- `src/aria/adapters/redis/state_store.py`
  - `_resolve_retry_policy`
  - `_execute(..., retry_profile=...)`

---

## 4) Ripple Effects (All Modified Files)
| File | Why it changed |
|---|---|
| `src/aria/adapters/redis/state_store.py` | Prefix-aware HITL keys, migration alias fallback/cleanup, Redis TIME, retry policy profiles, lock renew fast-fail profile |
| `src/aria/hitl/timeout_worker.py` | Leader timing validation, renew jitter schedule, Redis time polling, counters/metrics snapshot, stronger leader-loss handling |
| `src/aria/config/redis.py` | Added HITL legacy fallback switch and retry policy configuration fields; added default `hitl` key prefix |
| `src/aria/config/api.py` | Added `leader_renew_jitter_ratio` to HITL worker config |
| `src/aria/config/settings.py` | Added env parsing for new Redis retry settings and worker renew jitter ratio |
| `tests/unit/adapters/test_state_store_hitl_prefixing.py` | Prefix isolation + legacy-read fallback tests |
| `tests/unit/adapters/test_state_store_retry_policy.py` | Bounded retry and lock-renew fast-fail tests |
| `tests/unit/adapters/test_state_store_time_source.py` | Redis time parsing and in-memory fallback tests |
| `tests/unit/hitl/test_timeout_worker_config_guard.py` | Prod fail-fast / dev auto-correct timing guard tests |
| `tests/unit/hitl/test_timeout_worker_time_source.py` | Worker uses store server time tests |
| `tests/unit/hitl/test_timeout_worker_leader.py` | Leader-loss stop-processing behavior test |
| `tests/unit/hitl/test_timeout_worker.py` | Worker started event code test |
| `tests/unit/hitl/test_hitl_node_static_guard.py` | Static drift guards for single `submit_hitl_response` and CAS-first ordering |
| `tests/integration/test_hitl_pending_index_scalability.py` | Added many-future-items due-processing efficiency test |

No contract-breaking changes were introduced to API route signatures.

---

## 5) Test Inventory and What Each Test Proves

### Unit (new/updated in V2 pass)
1. `tests/unit/adapters/test_state_store_hitl_prefixing.py`
- `test_hitl_pending_keys_respect_configured_prefix`
- `test_hitl_pending_due_can_read_legacy_alias_when_enabled`
- `test_hitl_pending_prefix_isolation_between_environments`
Proves R1.

2. `tests/unit/adapters/test_state_store_retry_policy.py`
- `test_execute_retry_policy_is_bounded`
- `test_lock_renew_retry_profile_fails_fast`
Proves R5.

3. `tests/unit/adapters/test_state_store_time_source.py`
- `test_state_store_get_server_time_uses_redis_time_tuple`
- `test_inmemory_store_get_server_time_fallback`
Proves R4 store side.

4. `tests/unit/hitl/test_timeout_worker_config_guard.py`
- `test_timeout_worker_invalid_timing_fails_fast_in_production`
- `test_timeout_worker_invalid_timing_auto_corrects_in_development`
Proves R2 guard behavior.

5. `tests/unit/hitl/test_timeout_worker_time_source.py`
- `test_timeout_worker_prefers_store_server_time`
Proves R4 worker side.

6. `tests/unit/hitl/test_timeout_worker_leader.py` (updated)
- `test_worker_stops_processing_when_leader_is_lost`
Proves R2 renew-loss handling and no post-loss processing.

7. `tests/unit/hitl/test_timeout_worker.py` (updated)
- `test_timeout_worker_run_loop_emits_started_event_code`
Proves R6 started event telemetry path.

8. `tests/unit/hitl/test_hitl_node_static_guard.py`
- `test_submit_hitl_response_defined_once`
- `test_submit_hitl_response_prefers_cas_before_lock_fallback`
Proves R3 drift prevention.

### Integration
1. `tests/integration/test_hitl_timeout_multi_worker.py`
Proves single leader + no duplicate timeout emit in multi-worker simulation.

2. `tests/integration/test_hitl_timeout_cas_with_response_race.py`
Proves exactly-one-winner in timeout vs human-response race (R3).

3. `tests/integration/test_hitl_pending_index_scalability.py` (updated)
Proves due polling path avoids full scans and only due items are processed even with many future entries.

4. `tests/integration/test_hitl_api_routes_pending_index.py`
Proves route wiring uses scalable pending index methods.

5. `tests/integration/test_hitl_timeout_chaos.py`
Proves chaos resilience: transient failures do not cause duplicate expire.

### E2E-ish
1. `tests/e2e/test_hitl_timeout_startup_wiring.py`
Proves startup wiring, single expiration, and correlation integrity in app-lifespan path.

---

## 6) Repro Commands + Sample Outputs

Run from repo root: `D:\Projects\WorkFinder`

### Unit
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/hitl tests/unit/adapters/test_state_store_hitl_atomic.py tests/unit/adapters/test_state_store_hitl_prefixing.py tests/unit/adapters/test_state_store_retry_policy.py tests/unit/adapters/test_state_store_time_source.py tests/unit/adapters/test_redis_state_store.py tests/unit/test_hitl_node.py tests/unit/api/test_cors_policy.py tests/unit/api/test_websocket_correlation_parity.py -q
```
Observed: `49 passed`

### Integration
```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_hitl_timeout_cas_with_response_race.py tests/integration/test_hitl_pending_index_scalability.py tests/integration/test_hitl_api_routes_pending_index.py tests/integration/test_hitl_timeout_chaos.py -q
```
Observed: `6 passed`

### E2E-ish
```powershell
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests/e2e/test_hitl_timeout_startup_wiring.py -q -m e2e
```
Observed: `1 passed`

### Dedicated worker sanity
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m aria.hitl.timeout_worker --mode dedicated --once
```
Observed: exit `0`

### Log snippet evidence
From `test_hitl_timeout_multi_worker.py -s`:
```text
HITL timeout worker event event_code=HITL_TIMEOUT_WORKER_LEADER_ELECTED ... leader_gauge=1 ...
HITL timeout worker event event_code=HITL_EXPIRED ... hitl_request_id=req-multi trace_id=trace-multi ...
```

From `test_timeout_worker_config_guard.py -s`:
```text
Adjusted unsafe HITL timeout worker timing in non-production ... corrected_leader_renew_interval_seconds=4 ...
```

From `test_hitl_timeout_chaos.py -s`:
```text
HITL timeout worker event event_code=HITL_EXPIRE_ERROR ... reason=exception ...
HITL timeout worker event event_code=HITL_EXPIRED ... (single final expire)
```

---

## 7) Final PASS/FAIL Checklist
| Requirement | Status | Evidence |
|---|---|---|
| R1 Prefix-aware pending keys + migration compatibility | PASS | `state_store.py` key helpers + fallback alias logic; `test_state_store_hitl_prefixing.py` |
| R2 Renew/TTL guard + jitter + leader-loss handling | PASS | `_build_runtime_config`, `_schedule_next_renew`, `_acquire_or_renew_leader`; `test_timeout_worker_config_guard.py`, `test_timeout_worker_leader.py` |
| R3 Single authoritative `submit_hitl_response` | PASS | `hitl.py` single function + CAS-first path; `test_hitl_node_static_guard.py`, race integration test |
| R4 Time source robustness | PASS | `StateStore.get_server_time`, worker `_resolve_now_ts`; `test_state_store_time_source.py`, `test_timeout_worker_time_source.py` |
| R5 Bounded/configurable retry + renew fast mode | PASS | `RedisConfig` retry fields + `_resolve_retry_policy` + lock profile; `test_state_store_retry_policy.py` |
| R6 Telemetry counters + event codes | PASS | worker counters + structured event codes in logs; `test_timeout_worker.py` and `-s` log evidence |
| Multi-worker no duplicate timeout emit | PASS | `test_hitl_timeout_multi_worker.py` |
| Scalability due polling behavior | PASS | `test_hitl_pending_index_scalability.py` |
| Startup wiring E2E-ish | PASS | `test_hitl_timeout_startup_wiring.py` |

All requested acceptance criteria in this V2 pass are satisfied with reproducible evidence.
