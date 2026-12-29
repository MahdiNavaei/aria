# HITL Wiring Hardening Report

## Executive Summary
This hardening pass fixed the runtime wiring around HITL timeout processing and API startup so behavior remains correct under multi-process/multi-worker deployment.

Implemented outcomes:
- Leader election for timeout worker using Redis owner-aware lock (`acquire/renew/release`).
- Atomic HITL terminal transitions (`pending -> expired` and `pending -> responded`) with CAS semantics.
- Exactly-once-ish expiration event emission (`HITL_EXPIRED` emitted only when atomic transition succeeds).
- Correlation integrity (`trace_id`, `session_id`, `request_id`, `step_id`, `call_id`) preserved end-to-end.
- Scalable pending index using sorted-set due polling (`ZRANGEBYSCORE`) with backward-compatible set fallback.
- Startup/security wiring hardened for CORS (`Prod Fail / Dev Safe`) and WebSocket correlation parity.
- Dedicated worker entrypoint added (`python -m aria.hitl.timeout_worker --mode dedicated` and `aria-hitl-worker` script).

Verification status:
- Unit: `16 passed`
- Integration core: `4 passed`
- Chaos: `1 passed`
- E2E-ish: `1 passed`
- Dedicated worker sanity CLI: exit code `0`

## Current Issues (Before Fix) and Why They Mattered
1. Multi-worker duplication risk: API lifespan runs per worker, so multiple timeout loops could run concurrently.
2. Non-atomic expiration flow risk: read/decide/write/emit could race and emit duplicate expiration events.
3. Correlation drift: `trace_id` could be derived incorrectly (`trace_id=session_id`) instead of using stored trace context.
4. Pending-index scalability risk: full-set scans (`SMEMBERS`) do not scale and can leak stale pending entries if cleanup drifts.
5. CORS unsafe startup combos: wildcard origins with credentials is unsafe and should fail/auto-correct by environment.
6. WebSocket parity gap: correlation/auth behavior for WS needed explicit, consistent runtime wiring.

## New Architecture
### Architecture Diagram
```text
API Startup (FastAPI lifespan)
  -> start_hitl_timeout_worker(run_mode="api")
     -> HITLTimeoutWorkerService
        -> Leader Election (Redis lock with owner+ttl+renew)
        -> Fetch due sessions (hitl_pending_due via ZRANGEBYSCORE)
        -> Atomic transition (hitl_expire_if_pending CAS)
        -> Emit HITL_EXPIRED only if changed==true
        -> Log event_code + correlation fields

Dedicated Mode (optional)
  -> python -m aria.hitl.timeout_worker --mode dedicated [--once]
  -> same service and same lock/CAS semantics
```

### Core Design Decisions
1. Hybrid mode retained: API-embedded worker + dedicated worker entrypoint, both protected by the same distributed leader lock.
2. Atomic transition authority moved into store methods:
   - `hitl_expire_if_pending(session_id, now_ts)`
   - `hitl_respond_if_waiting(session_id, request_id, response, responded_at)`
3. Event emission constrained to atomic-success path:
   - `changed == true` => emit `HITL_EXPIRED`
   - `changed == false` => emit/log skip (`HITL_EXPIRE_SKIPPED_ALREADY_RESOLVED`)
4. Pending-index migration is backward-compatible:
   - Primary: zset (`aria:hitl:pending_by_expiry`)
   - Compatibility: set (`aria:hitl:pending`)

## Ripple Effects & Compatibility
| File | Change | Compatibility Notes |
|---|---|---|
| `src/aria/adapters/redis/state_store.py` | Added owner-aware lock methods, scalable pending index methods, atomic HITL CAS methods for Redis and InMemory backends | Legacy methods kept (`acquire_lock`, `release_lock`, set fallback paths) |
| `src/aria/hitl/timeout_worker.py` | Refactored to `HITLTimeoutWorkerService`; leader election, due polling, atomic expire flow, event taxonomy, dedicated CLI mode | `start_hitl_timeout_worker` and `stop_hitl_timeout_worker` preserved |
| `src/aria/api/main.py` | Added CORS runtime guard builder, config-aware startup wiring | Existing app entrypoint unchanged |
| `src/aria/config/api.py` | Added `HITLTimeoutWorkerConfig`; expanded `CORSConfig` and `WebSocketConfig` | Backward-compatible defaults supplied |
| `src/aria/config/settings.py` | Added env parsing for CORS unsafe policy, WS auth/correlation options, HITL worker runtime params | Existing env behavior preserved; new envs optional |
| `src/aria/core/brain/nodes/hitl.py` | HITL create path now stores correlation IDs and expiry index metadata; response/timeout paths use CAS methods where available | Fallback path retained for older stores |
| `src/aria/api/routes/hitl.py` | Routes now use scalable pending index APIs (`hitl_pending_count`, `hitl_pending_latest`) | Fallback to legacy set members remains |
| `src/aria/api/websocket/server.py` | Correlation extraction/wiring hardening and optional WS token guard | Default behavior remains non-breaking (`require_token=False`) |
| `pyproject.toml` | Added `aria-hitl-worker` script entrypoint | Existing scripts unaffected |
| `tests/**` files listed below | Added coverage for lock/CAS/index/correlation/CORS/multi-worker/chaos/e2e | No production behavior impact |

## Security Posture
### CORS Hardening (`Prod Fail / Dev Safe`)
Code location:
- `src/aria/api/main.py` -> `_build_cors_runtime_config(...)`

Behavior:
1. If `origins` includes `*` and `allow_credentials=True`:
   - In production with `prod_fail_dev_safe`: raise startup error.
   - In non-production: auto-correct `allow_credentials=False` and log warning.
2. `allow_methods` and `allow_headers` now come from config instead of hardcoded values.

Evidence:
- `tests/unit/api/test_cors_policy.py`
  - `test_cors_wildcard_with_credentials_fails_in_production`
  - `test_cors_wildcard_with_credentials_auto_corrects_in_non_production`

### WebSocket Correlation Parity
Code location:
- `src/aria/api/websocket/server.py`
  - `_resolve_ws_correlation_ids(...)`
  - `_authorize_ws_connection(...)`
  - `_emit_human_action(..., trace_id=...)`

Behavior:
1. `trace_id`, `session_id`, `request_id` resolved from headers/query with deterministic precedence.
2. Outbound human-action events carry resolved trace context (no forced `trace_id=session_id`).
3. Optional WS token guard available via config (`require_token`).

Evidence:
- `tests/unit/api/test_websocket_correlation_parity.py`

## Test Inventory & Proof
### Unit Tests
| Test file | What it proves |
|---|---|
| `tests/unit/hitl/test_timeout_worker_atomic.py` | Concurrent worker passes still yield one atomic expiration + one emitted event |
| `tests/unit/hitl/test_timeout_worker_leader.py` | Single leader semantics and lock-loss detection on renew failure |
| `tests/unit/hitl/test_timeout_trace_propagation.py` | `HITL_EXPIRED` context uses stored `trace_id` from HITL state |
| `tests/unit/adapters/test_state_store_hitl_atomic.py` | CAS expire/response correctness, request-id mismatch rejection, pending cleanup, owner-lock semantics |
| `tests/unit/hitl/test_pending_index_zset.py` | Due/latest paths prefer zset and avoid full set scan in normal path |
| `tests/unit/api/test_cors_policy.py` | Unsafe CORS combo rejected/corrected based on environment policy |
| `tests/unit/api/test_websocket_correlation_parity.py` | WS correlation extraction and trace propagation parity |

### Integration Tests
| Test file | What it proves |
|---|---|
| `tests/integration/test_hitl_timeout_multi_worker.py` | Multi-worker simulation results in single leader expiration and single emitted event |
| `tests/integration/test_hitl_timeout_cas_with_response_race.py` | Timeout vs human response race resolves to exactly one terminal transition |
| `tests/integration/test_hitl_pending_index_scalability.py` | Due polling uses scalable index path and avoids set scan |
| `tests/integration/test_hitl_api_routes_pending_index.py` | API pending routes are wired to scalable index APIs |
| `tests/integration/test_hitl_timeout_chaos.py` | Under transient store failures + randomized delay, no duplicate expiration event appears |

### E2E-ish Test
| Test file | What it proves |
|---|---|
| `tests/e2e/test_hitl_timeout_startup_wiring.py` | API startup wiring launches worker, expires pending HITL once, emits one timeout event with correct correlation IDs |

## Repro Commands and Observed Results
Run from repo root `D:\Projects\WorkFinder`:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/hitl tests/unit/adapters/test_state_store_hitl_atomic.py tests/unit/api/test_cors_policy.py tests/unit/api/test_websocket_correlation_parity.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_hitl_timeout_cas_with_response_race.py tests/integration/test_hitl_pending_index_scalability.py tests/integration/test_hitl_api_routes_pending_index.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hitl_timeout_chaos.py -q
$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_hitl_timeout_startup_wiring.py -q -m e2e
$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe -m aria.hitl.timeout_worker --mode dedicated --once
```

Observed summary:
- Unit slice: `16 passed`
- Integration core slice: `4 passed`
- Chaos slice: `1 passed`
- E2E-ish slice: `1 passed`
- Dedicated worker CLI: exit `0`

Sample runtime logs (captured with `-s`):
```text
HITL timeout worker event event_code=HITL_TIMEOUT_WORKER_LEADER_ELECTED ...
HITL timeout worker event event_code=HITL_EXPIRED session_id=sess-multi-worker trace_id=trace-multi hitl_request_id=req-multi ...
HITL timeout worker event event_code=HITL_EXPIRE_SKIPPED_ALREADY_RESOLVED session_id=sess-scalability reason=already_resolved ...
HITL timeout worker event event_code=HITL_TIMEOUT_WORKER_STARTED run_mode=api ...
```

Dedicated worker sanity log snippet:
```text
Dedicated HITL worker started while config flag is disabled event_code=HITL_TIMEOUT_WORKER_STARTED reason=dedicated_worker_disabled_in_config run_mode=dedicated
StateStore connected host=localhost port=6379
HITL timeout worker event event_code=HITL_TIMEOUT_WORKER_LEADER_ELECTED owner=dedicated:... run_mode=dedicated worker_id=dedicated:...
```

## Acceptance Checklist (PASS/FAIL)
| Requirement | Status | Evidence |
|---|---|---|
| Multi-worker: only one leader performs expiration | PASS | `tests/integration/test_hitl_timeout_multi_worker.py`, `tests/unit/hitl/test_timeout_worker_leader.py` |
| Atomic `pending -> expired` transition | PASS | `hitl_expire_if_pending` in `src/aria/adapters/redis/state_store.py`, `tests/unit/adapters/test_state_store_hitl_atomic.py` |
| `HITL_EXPIRED` emitted at most once per request | PASS | `tests/unit/hitl/test_timeout_worker_atomic.py`, `tests/integration/test_hitl_timeout_multi_worker.py` |
| `trace_id` preserved from original state (not replaced by session ID) | PASS | `src/aria/core/brain/nodes/hitl.py`, `src/aria/hitl/timeout_worker.py`, `tests/unit/hitl/test_timeout_trace_propagation.py`, `tests/unit/api/test_websocket_correlation_parity.py` |
| Pending index cleanup/scalability | PASS | `hitl_pending_due/count/latest/remove` in `src/aria/adapters/redis/state_store.py`, `tests/unit/hitl/test_pending_index_zset.py`, `tests/integration/test_hitl_pending_index_scalability.py` |
| CORS wildcard+credentials unsafe in production | PASS | `_build_cors_runtime_config` in `src/aria/api/main.py`, `tests/unit/api/test_cors_policy.py` |
| WS correlation parity exists | PASS | `_resolve_ws_correlation_ids` and `_emit_human_action` in `src/aria/api/websocket/server.py`, `tests/unit/api/test_websocket_correlation_parity.py` |
| Timeout vs human response race is single-terminal | PASS | `hitl_respond_if_waiting` CAS + `tests/integration/test_hitl_timeout_cas_with_response_race.py` |
| Chaos resilience (no double-expire under transient failure) | PASS | `tests/integration/test_hitl_timeout_chaos.py` |

## Notes and Remaining Risk
1. Exactly-once behavior is implemented as exactly-once-ish with distributed lock + atomic CAS + idempotent event gate by `changed` transition.
2. Dedicated worker mode is intentionally opt-in via config, with runtime warning if launched while disabled.
3. WS auth parity is implemented as optional guard to avoid breaking existing deployments (`require_token=False` by default).
