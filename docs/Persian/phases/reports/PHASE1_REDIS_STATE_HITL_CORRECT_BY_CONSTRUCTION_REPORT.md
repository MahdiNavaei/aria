# PHASE1_REDIS_STATE_HITL_CORRECT_BY_CONSTRUCTION_REPORT

## 1) Executive Summary (guarantees now true)

### Reality Findings
- Locking در state store از owner-string ساده به lease token + fencing ارتقا یافت.
- HITL terminal transitions اکنون versioned و dedupe-aware هستند (`version`, `last_transition_id`, `terminal_transition_id`, `fencing_token`).
- timeout worker فقط هنگام `changed=true` رویداد terminal صادر می‌کند و metrics جدید برای conflict/dedupe/recovery ارائه می‌دهد.
- Redis key taxonomy رسمی و lint CI برای جلوگیری از prefix drift اضافه شد.

### Issues / Risks
- topology هنوز single-primary Redis است؛ split-brain/replication race در سطح infra کامل حذف نشده است.

### Recommendations
- برای Phase 2 گزینه Sentinel/Cluster + failover drill واقعی با Redis حقیقی (نه in-memory) اجرا شود.

---

## 2) Redis Topology & Locking Assumptions (Path A justification)

### Reality Findings
- Path A اعمال شد: single primary + lease tokens + fencing + CAS compensating controls.
- سند topology اضافه شد: `Docs/redis-topology-and-locking-assumptions.md`.

### Issues / Risks
- lock continuity در failover ناگهانی وابسته به infra behavior است.

### Recommendations
- تا قبل از Phase 2، همه terminal transitions فقط از مسیر CAS/fencing عبور کنند و bypass جدید ممنوع بماند.

---

## 3) Lock/Lease Design (NX/PX, safe unlock/renew, renew/backoff policies, Lua safety)

### Reality Findings
- فایل: `src/aria/adapters/redis/state_store.py`
  - `acquire_lock_lease(resource_key, owner_id, ttl_ms, max_attempts)` با Lua + `PSETEX` + fencing counter.
  - `renew_lock_lease(resource_key, token, ttl_ms)` فقط با token صحیح.
  - `release_lock_lease(resource_key, token)` فقط با token صحیح.
  - wrappers legacy حفظ شدند: `acquire_lock_with_owner`, `renew_lock`, `release_lock_with_owner`.
- Retry acquire bounded + jittered است (config-driven).

### Issues / Risks
- token mismatch در call-siteهای legacy اگر به owner-only بسنده کنند می‌تواند renew/release را false کند (fail-closed).

### Recommendations
- callerهای critical (مثل worker leader) فقط token path را استفاده کنند؛ owner fallback صرفاً backward-compat باقی بماند.

---

## 4) Fencing Strategy

### Reality Findings
- fencing counter خانواده `fence:*` اضافه شد.
- stale owner writes در transitions با `stale_fencing` رد می‌شوند.
- timeout worker هنگام leadership fencing token را نگه می‌دارد و در expire calls استفاده می‌کند.

### Issues / Risks
- recordهای legacy ممکن است `fencing_token` نداشته باشند.

### Recommendations
- در migration بعدی، backfill اختیاری برای stateهای طولانی‌عمر اجرا شود.

---

## 5) HITL Atomic Operations & invariants/state diagram

### Reality Findings
- `hitl_expire_if_pending` و `hitl_respond_if_waiting` اکنون:
  - expected-state guard (`pending` + `waiting`)
  - version increment
  - transition-id dedupe
  - fencing monotonic check
  - terminal-once semantics
- Brain HITL node (`src/aria/core/brain/nodes/hitl.py`) `transition_id` را به مسیر atomic پاس می‌دهد.

### Issues / Risks
- اگر caller transition_id ثابت و صحیح پاس ندهد dedupe فقط با state terminal فعال می‌ماند، نه semantic dedupe کامل.

### Recommendations
- قرارداد رسمی transition_id برای callerها در فاز بعد تثبیت شود (مثلاً deterministic key per action).

---

## 6) CAS/Idempotency Strategy

### Reality Findings
- `apply_transition_cas(...)` به StateStore/InMemory اضافه شد.
- خروجی typed: `TransitionOutcome` در `src/aria/adapters/redis/types.py`.
- forensics fields (`version`, `transition_id`) در responses برگشت داده می‌شوند.

### Issues / Risks
- CAS generic helper هنوز روی top-level patch متمرکز است (nested merge policy ساده است).

### Recommendations
- برای mutationهای nested پیچیده، patch schema رسمی تعریف شود.

---

## 7) Redis Key Taxonomy + TTL + Recovery Sweep

### Reality Findings
- taxonomy رسمی: `contracts/redis/key_taxonomy.yml`.
- lint script: `scripts/ci/check_redis_key_taxonomy.py`.
- recovery sweep bounded:
  - `hitl_recovery_sweep(now_ts, limit)` در StateStore/InMemory
  - worker از sweep نتیجه `scanned/quarantined` را ثبت می‌کند.

### Issues / Risks
- lint regex-based است و dynamic key construction غیرمتعارف را به‌صورت best-effort پوشش می‌دهد.

### Recommendations
- هر key-family جدید باید فقط از helper `_prefix(...)` ساخته شود تا lint coverage کامل بماند.

---

## 8) Observability + Alerts

### Reality Findings
- counters جدید در worker snapshot:
  - `lock_acquire_success_count`, `lock_acquire_fail_count`
  - `cas_conflict_retries`, `transition_dedup_hits`
  - `recovery_sweep_scanned`, `recovery_sweep_quarantined`
- log context شامل `leader_fencing_token` شده است.

### Issues / Risks
- alert ruleهای Prometheus/Grafana برای این counters هنوز تعریف نشده‌اند.

### Recommendations
- alerting thresholds (P0/P1) برای lock_renew_fail و cas_conflict spike در فاز بعد تعریف شود.

---

## 9) Test Results (commands, expected, actual, pass/fail)

### Reality Findings
- Commands executed:
  - `.\.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_state_store_hitl_atomic.py tests/unit/hitl/test_timeout_worker_atomic.py tests/unit/adapters/test_state_store_locking_strict.py tests/unit/adapters/test_state_store_fencing.py tests/unit/adapters/test_state_store_hitl_atomic_strict.py tests/unit/adapters/test_state_store_cas_versioning.py tests/unit/adapters/test_state_store_lua_safety_guard.py tests/unit/adapters/test_redis_key_taxonomy_lint.py -q`
  - `.\.venv\Scripts\python.exe -m pytest tests/integration/test_hitl_multi_worker_no_double_move.py tests/integration/test_lock_crash_restart_semantics.py tests/integration/test_stale_owner_pause_gc.py tests/integration/test_failover_drill_single_primary_path_a.py tests/integration/test_redis_key_taxonomy_ttl_enforcement.py tests/integration/test_recovery_sweep_bounded.py tests/integration/test_hitl_timeout_chaos_latency_failures.py -q`
  - `.\.venv\Scripts\python.exe -m pytest tests/unit/hitl -q`
  - `.\.venv\Scripts\python.exe -m pytest tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_hitl_timeout_cas_with_response_race.py tests/integration/test_hitl_pending_index_scalability.py tests/integration/test_hitl_api_routes_pending_index.py tests/integration/test_hitl_timeout_chaos.py -q`
  - `.\.venv\Scripts\python.exe scripts/schema_check.py --repo-root .`
  - `.\.venv\Scripts\python.exe scripts/ci/check_topic_ownership.py --repo-root .`
  - `.\.venv\Scripts\python.exe scripts/capability_smoke_check.py --repo-root .`
  - `.\.venv\Scripts\python.exe scripts/ci/check_capability_presence.py --repo-root .`
  - `.\.venv\Scripts\python.exe scripts/ci/check_redis_key_taxonomy.py --repo-root .`
  - `$env:PYTHONPATH='src'; .\.venv\Scripts\python.exe scripts/redis_failover_drill.py --workers 8 --rounds 5`
- Actual results:
  - Unit+baseline slice: **17 passed**
  - Phase1 integration slice: **7 passed**
  - HITL unit regression: **15 passed**
  - HITL integration regression: **6 passed**
  - Phase0 governance parity scripts: **PASS**
  - Failover drill result: `{applied: 1, skipped: 39, final_status: expired}`

### Issues / Risks
- Full `tests/unit/adapters -q` دو failure در `tests/unit/adapters/test_ml_adapter.py` داشت (خارج از scope Redis/HITL).

### Recommendations
- failures ML adapter در backlog مستقل triage شود؛ blocking برای Phase1 lock/HITL محسوب نشد.

---

## 10) Rollback Plan

### Reality Findings
- تغییرات additive و backward-compatible wrappers حفظ شده‌اند.
- rollback کم‌ریسک:
  1. استفاده callerها از مسیر token/fencing را موقتاً disable و owner wrappers حفظ شود.
  2. `check_redis_key_taxonomy.py` را فقط warn-mode در pipeline اجرا کنید (درصورت نیاز موقت).
  3. recovery sweep limit را پایین بیاورید یا disable-run در worker.

### Issues / Risks
- rollback کامل به owner-only model ایمنی stale owner را ضعیف می‌کند.

### Recommendations
- rollback باید time-boxed باشد و با issue ticket + deadline انجام شود.

---

## 11) Open Questions / Phase 2 Dependencies

### Reality Findings
- Path A کامل شد، ولی infra HA behavior هنوز با single-primary limit دارد.

### Issues / Risks
- نبود Redis HA production-grade (Sentinel/Cluster) در failure scenarioهای واقعی.
- نبود standardized transition-id policy shared across all HITL callers.

### Recommendations
- Phase 2:
  - ارزیابی Sentinel/Cluster + failover drills روی Redis واقعی.
  - standard transition-id contract across API/worker/brain.
  - metric-to-alert mapping رسمی (SLO-based) برای lock/cas/recovery counters.
