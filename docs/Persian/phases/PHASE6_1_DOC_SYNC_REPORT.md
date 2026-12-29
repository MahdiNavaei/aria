# PHASE6_1_DOC_SYNC_REPORT.md

## خلاصه
این گزارش، هم‌راستاسازی مستندات فارسی فاز 6.1 را ثبت می‌کند. هدف فاز 6.1 بستن ریسک‌های تولیدی یادگیری (A/B/C) و تقویت operational readiness (D/E/F/G) بوده است.

## Mapping: Code Change -> Docs Touched -> Reason -> Evidence

| Code Change | Docs Touched | Reason | Evidence |
|---|---|---|---|
| `src/aria/core/hand/remote_runner.py` + تنظیمات `tooling_execution` | `phase-05-hand.md`, `phase-29-mcp-plugins-learning-guardrails.md`, `phase-10-safety.md` | enforce allowlist هویت runner در production و check تطابق identity در receipt | `tests/integration/test_phase6_1_remote_runner_allowlist.py` + gate fail-closed production |
| `scripts/ci/check_phase6_1_learning_prod_hardening.py` | `phase-33-ci-governance-enforcement.md`, `phase-09-testing.md`, `phase-13-observability.md` | اضافه شدن گیت fail-closed برای allowlist/signing/probe/break-glass/attribution | اجرای واقعی gate با خروجی `pass=true` |
| break-glass + signing controls | `phase-07-learning.md`, `phase-10-safety.md`, `phase-33-ci-governance-enforcement.md` | اجباری شدن trail قابل audit (audit + manifest) و strict signing | `tests/integration/test_phase6_1_signing_break_glass_audit.py` |
| sandbox probe و canary block | `phase-10-safety.md`, `phase-09-testing.md` | جلوگیری از canary در runtime misconfigured | `tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py` |
| threshold tuning proposal-only | `phase-07-learning.md`, `phase-14-artifacts.md` | تیونینگ هفتگی baseline بدون auto-apply | `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`, `tests/integration/test_phase6_1_threshold_tuning_pipeline.py` |
| backend parity + optimistic conflict | `phase-07-learning.md`, `phase-14-artifacts.md` | deterministic registry abstraction و جلوگیری از conflict مبهم | `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`, `tests/integration/test_phase6_1_registry_optimistic_conflict.py` |
| rollout attribution backfill utility | `phase-13-observability.md`, `phase-14-artifacts.md`, `phase-09-testing.md` | بستن گپ legacy attribution و سبز شدن strict gate | `scripts/learning/backfill_rollout_attribution.py` + `tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py` |

## فایل‌های فاز فارسی که آپدیت شدند
- `Docs/Persian/phases/phase-05-hand.md`
- `Docs/Persian/phases/phase-07-learning.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-14-artifacts.md`
- `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## Evidence Commands Snapshot
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/core/learning_artifacts tests/unit/scripts/test_phase6_1_learning_gate_scripts.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase6_1_remote_runner_allowlist.py tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py tests/integration/test_phase6_1_signing_break_glass_audit.py tests/integration/test_phase6_1_rollout_attribution_payload.py tests/integration/test_phase6_1_threshold_tuning_pipeline.py tests/integration/test_phase6_1_registry_optimistic_conflict.py tests/integration/test_phase6_1_sandbox_probe_paths.py -q
$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase6_1_learning_forced_rollback_attribution.py -q -m e2e
.\.venv\Scripts\python.exe scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .
```

## وضعیت نهایی
- ریسک‌های A/B/C بسته شدند.
- بهبودهای D/E/F/G evidence-backed هستند.
- گیت‌های قبلی Phase0..5 شکسته نشده‌اند و parity حفظ شده است.
