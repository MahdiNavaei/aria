# PHASE0 Doc Sync Report

Date: 2026-02-21  
Scope: Sync of Persian phase docs aligned with Phase 0 system contract and release gate implementation.

## Code Change -> Phase Doc Mapping

| Code change | Phase docs touched | Reason |
| --- | --- | --- |
| `src/aria/core/events/envelope_contract.py` (new canonical envelope runtime contract) | `Docs/Persian/phases/phase-01-events-data.md` | Phase 1 event model باید با mandatory fields و trace header mirroring هم‌راستا شود. |
| `src/aria/models/events/envelope.py` (Phase0 fields added) | `Docs/Persian/phases/phase-01-events-data.md` | Envelope section در فاز 1 باید واقعیت جدید `created_at/run_id/correlation_id/...` را منعکس کند. |
| `src/aria/adapters/kafka/event_bus.py`, `src/aria/adapters/kafka/consumer.py` (validation on publish/consume) | `Docs/Persian/phases/phase-01-events-data.md`, `Docs/Persian/phases/phase-13-observability.md`, `Docs/Persian/phases/phase-32-observability-completion.md` | این تغییر روی data correctness و observability telemetry مستقیم اثر دارد. |
| `contracts/event_envelope/**`, `contracts/kafka/**` | `Docs/Persian/phases/phase-01-events-data.md`, `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | Governance artifacts از حالت مفهومی به فایل‌های enforceable تبدیل شدند. |
| `scripts/schema_check.py`, `scripts/schema_register_dry_run.py` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | CI governance باید schema checks واقعی و compatibility dry-run را نشان دهد. |
| `scripts/ci/check_topic_ownership.py`, `contracts/kafka/topics.yml` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | Topic ownership gate اضافه شده و باید در phase CI ثبت شود. |
| `scripts/capability_smoke_check.py`, `scripts/ci/check_capability_presence.py`, `contracts/capability_guard/**` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | V1 capability no-deletion guard به release gates اضافه شد. |
| `.github/workflows/phase0_release_gates.yml`, `.github/CODEOWNERS` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | Enforcement عملیاتی در CI/Review policy باید مستند شود. |
| `scripts/generate_aria_master_pipeline_report.py` (`manifest.json` support), `scripts/ci/check_report_evidence.py` | `Docs/Persian/phases/phase-13-observability.md`, `Docs/Persian/phases/phase-32-observability-completion.md`, `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | Evidence gate برای report/release traceability اضافه شد. |

## Updated Files

- `Docs/Persian/phases/phase-01-events-data.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-32-observability-completion.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`
- `Docs/Persian/phases/PHASE0_DOC_SYNC_REPORT.md`

## Notes

- Sync only covered phase docs directly aligned with Phase 0 scope.
- No runtime feature was removed; updates are additive/backward-compatible.
