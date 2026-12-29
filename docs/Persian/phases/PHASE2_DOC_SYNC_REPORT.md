# PHASE2_DOC_SYNC_REPORT

## Summary
این فایل هم‌ترازی مستندات فارسی با تغییرات واقعی Phase 2 (Reliability Semantics) را ثبت می‌کند.

## Code Change -> Docs Mapping

| Code Change | Docs Updated | Reason |
|---|---|---|
| `src/aria/adapters/kafka/consumer.py` | `phase-01-events-data.md`, `phase-09-testing.md`, `phase-10-safety.md`, `phase-13-observability.md` | مسیر runtime run/step/action با idempotency/retry/dlq/backpressure تغییر کرد. |
| `src/aria/core/reliability/idempotency.py` | `phase-01-events-data.md`, `phase-18-deterministic-replay.md` | کلید deterministic و state transition برای duplicate/replay اضافه شد. |
| `src/aria/core/reliability/retry_policy.py` + `config/retry_policy.yml` | `phase-09-testing.md`, `phase-10-safety.md` | bounded retry + jitter و طبقه‌بندی transient/permanent اعمال شد. |
| `src/aria/core/reliability/circuit_bulkhead.py` | `phase-10-safety.md`, `phase-13-observability.md` | fail-fast isolation برای dependency outage/saturation اضافه شد. |
| `src/aria/core/reliability/backpressure.py` + `config/rate_limits.yml` | `phase-13-observability.md`, `phase-33-ci-governance-enforcement.md` | backpressure pause/resume و token-bucket rate limiting به worker اضافه شد. |
| `src/aria/core/reliability/dlq_router.py` | `phase-18-deterministic-replay.md`, `phase-10-safety.md` | DLQ enriched + quarantine semantics اضافه شد. |
| `scripts/replay_cli.py` | `phase-18-deterministic-replay.md`, `phase-33-ci-governance-enforcement.md` | replay operator-gated (`--confirm`) برای re-drive امن اضافه شد. |

## Test Evidence linked to docs
- `tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py`
- `tests/integration/test_slice_dlq_replay_no_double_effect.py`
- `tests/integration/test_slice_backpressure_pause_resume.py`
- `tests/unit/core/reliability/test_retry_policy.py`
- `tests/unit/core/reliability/test_idempotency.py`
- `tests/unit/core/reliability/test_circuit_bulkhead.py`
- `tests/unit/core/reliability/test_backpressure.py`
- `tests/unit/core/reliability/test_dlq_router.py`
- `tests/unit/scripts/test_replay_cli.py`

## Notes
- تغییرات Phase 2 additive هستند و هیچ capability از V1 حذف/disable نشده است.
- گیت‌های Phase0 بعد از تغییرات دوباره اجرا و pass شدند.

