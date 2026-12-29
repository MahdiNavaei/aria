# Phase 3 Doc Sync Report

## Summary
این فایل mapping رسمی تغییرات کد Phase 3 به اسناد فارسی هم‌راستا را ثبت می‌کند.

## Code -> Docs Mapping

| Code Change | Phase Docs Updated | Reason |
|---|---|---|
| `src/aria/adapters/kafka/consumer.py` retry stream + ordered retry + breaker telemetry | `phase-01-events-data.md`, `phase-13-observability.md`, `phase-18-deterministic-replay.md`, `phase-33-ci-governance-enforcement.md` | تغییرات دیتاپلین رویداد، ترتیب replay، و telemetry باید در docs عملیات/حاکمیت منعکس شود |
| `src/aria/core/reliability/retry_stream.py` | `phase-01-events-data.md`, `phase-18-deterministic-replay.md` | مسیر tiered retry و header contract جدید |
| `src/aria/core/reliability/ordered_retry.py` + `src/aria/adapters/redis/state_store.py` ordered APIs | `phase-18-deterministic-replay.md`, `phase-10-safety.md` | جلوگیری از reorder در same-key و کاهش ریسک side-effect |
| `src/aria/core/teacher_judge/adapters.py` redaction fail-closed + connector idempotency | `phase-10-safety.md`, `phase-09-testing.md` | سخت‌گیری safety boundary و اثبات تستی |
| `src/aria/core/teacher_judge/ladder.py` + `src/aria/core/teacher_judge/modes.py` | `phase-10-safety.md`, `phase-09-testing.md` | mode matrix و deterministic escalation |
| `src/aria/core/teacher_judge/learning.py` apply modes + rollout reason codes | `phase-07-learning.md`, `phase-09-testing.md` | رفتار apply-mode و idempotent replay |
| `contracts/kafka/topics.yml`, `contracts/kafka/compatibility_policy.yml`, `contracts/kafka/schemas/aria.retry.t*/v1/schema.json` | `phase-01-events-data.md`, `phase-33-ci-governance-enforcement.md` | sync قرارداد runtime و governance |
| `contracts/teacher_judge/redaction_rules.yml` | `phase-10-safety.md` | policy-driven redaction enforcement |
| New tests: `tests/unit/teacher_judge/test_*_phase3.py`, `tests/unit/core/reliability/test_*_phase3.py`, `tests/integration/test_phase3_*.py` | `phase-09-testing.md` | evidence-backed verification |

## Commands Executed

1. `.\.venv\Scripts\python.exe -m pytest tests/unit/teacher_judge tests/unit/core/reliability tests/unit/scripts/test_phase3_schema_topic_alignment.py -q`
2. `.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase3_teacher_judge_loop_on_demand.py tests/integration/test_phase3_high_impact_gate_modes.py tests/integration/test_phase3_replay_no_double_learning_apply.py tests/integration/test_phase3_retry_stream_vs_dlq.py tests/integration/test_phase3_ordered_retry_preserves_order.py tests/integration/test_phase3_teacher_timeout_ladder_fallback.py tests/integration/test_phase3_breaker_telemetry_events.py -q`
3. `$env:ARIA_TJ_REAL_CONNECTOR='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase3_teacher_judge_stub_to_real_optin.py -q -m e2e`
4. `.\.venv\Scripts\python.exe scripts/schema_check.py --repo-root .`
5. `.\.venv\Scripts\python.exe scripts/ci/check_topic_ownership.py --repo-root .`
6. `.\.venv\Scripts\python.exe scripts/capability_smoke_check.py --repo-root .`
7. `.\.venv\Scripts\python.exe scripts/ci/check_capability_presence.py --repo-root .`
8. `.\.venv\Scripts\python.exe scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`
9. `.\.venv\Scripts\python.exe scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence`

## Result
- Unit/Scripting: PASS (`91 passed`)
- Integration: PASS (`8 passed`)
- E2E opt-in: PASS (`2 passed`)
- Governance parity scripts: PASS

