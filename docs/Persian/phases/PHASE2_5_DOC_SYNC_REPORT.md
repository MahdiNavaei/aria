# PHASE2_5_DOC_SYNC_REPORT

## Summary
این گزارش همگام‌سازی مستندات فارسی برای تغییرات واقعی Phase 2.5 Reliability Hardening Add-On را ثبت می‌کند.

## Mapping: Code Change -> Persian Phase Docs -> Reason
| Code change | Phase docs touched | Reason |
|---|---|---|
| `src/aria/models/events/envelope.py`, `src/aria/core/events/envelope_contract.py`, `src/aria/core/events/validator.py`, `contracts/event_envelope/v1/event_envelope.schema.json` | `Docs/Persian/phases/phase-01-events-data.md` | اجبار شناسه‌های `operation_id/action_id/idempotency_key` و governance قرارداد envelope |
| `tests/unit/events/test_envelope_operation_id_enforcement.py`, `tests/unit/events/test_envelope_contract.py` | `Docs/Persian/phases/phase-09-testing.md` | اثبات تستی enforcement قرارداد پیام |
| `src/aria/core/reliability/effect_ledger.py`, `src/aria/core/hand/executor.py` | `Docs/Persian/phases/phase-10-safety.md` | اجباری‌سازی idempotency در side-effectهای irreversible و جلوگیری از duplicate effect |
| `src/aria/core/reliability/metrics.py`, `src/aria/core/reliability/otel_messaging.py`, `src/aria/adapters/kafka/consumer.py`, `src/aria/adapters/kafka/event_bus.py` | `Docs/Persian/phases/phase-13-observability.md` | استانداردسازی observability و OTel messaging |
| `scripts/replay_cli.py`, `scripts/dlq_stats.py` | `Docs/Persian/phases/phase-18-deterministic-replay.md` | replay mode safety (`dry-run/shadow/apply --confirm`) + DLQ triage |
| `.github/workflows/phase2_5_reliability_gates.yml`, `scripts/ci/check_phase2_5_reliability_gates.py`, `scripts/generate_reliability_evidence_manifest.py` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | اضافه‌شدن release gates و evidence manifest برای Phase 2.5 |

## Evidence References
- Final technical report: `PHASE2_5_RELIABILITY_HARDENING_ADDON_REPORT.md`
- Reliability manifest: `outputs/master_pipeline_evidence/reliability_manifest.json`
- Sample triage/replay outputs:
  - `outputs/master_pipeline_evidence/phase2_5_samples/dlq_stats_sample.json`
  - `outputs/master_pipeline_evidence/phase2_5_samples/replay_dry_run_sample.json`

## Status
- Doc sync: Completed
- Scope alignment: Verified against actual code/test changes in Phase 2.5

## A+ Polish Sync Update
| Code change | Phase docs touched | Reason |
|---|---|---|
| src/aria/core/reliability/otel_messaging.py, src/aria/adapters/kafka/{consumer.py,event_bus.py} | Docs/Persian/phases/phase-13-observability.md | semconv stability opt-in + span links per message |
| src/aria/core/reliability/dlq_router.py | Docs/Persian/phases/phase-10-safety.md | DLQ fingerprint normalization with payload digest |
| 	ests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py | Docs/Persian/phases/phase-09-testing.md | اثبات dedupe پس از rebalance/restart |
| .github/workflows/phase2_5_reliability_gates.yml | Docs/Persian/phases/phase-33-ci-governance-enforcement.md | همگام‌سازی gateها با test slice جدید |
