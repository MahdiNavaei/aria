# PHASE7_DOC_SYNC_REPORT

## خلاصه
همگام‌سازی اسناد Phase 7 برای بخش‌های هم‌راستا با پیاده‌سازی واقعی eval harness انجام شد. این sync فقط روی فازهای مرتبط با testing، observability، deterministic replay، CI governance و learning-eval integration اعمال شد.

## نگاشت تغییرات کد به اسناد فاز
| تغییر کد | سند فاز به‌روزشده | دلیل | شواهد |
|---|---|---|---|
| `src/aria/eval_harness/{models,repository,runner,evaluators,budgets,replay,trace_manifest,change_detector}.py` | `phase-09-testing.md` | هسته ارزیابی deterministic و matrix testing به Phase 9 مربوط است. | `tests/unit/eval_harness/*`, `tests/integration/test_phase7_eval_harness_matrix.py` |
| `evals/golden/*` + `scripts/eval/generate_phase7_baseline.py` + `scripts/ci/check_phase7_deterministic_replay.py` | `phase-18-deterministic-replay.md`, `phase-34-golden-traces-testing.md` | replay hash baseline و گیت deterministic replay فعال شد. | `outputs/master_pipeline_evidence/phase7_replay_diff.json` |
| تولید trace manifest و replay proof در runner | `phase-13-observability.md` | traceability سناریوها در artifact استاندارد شد. | `evals/results/*.trace_manifest.json` |
| `.github/workflows/phase7_evaluation_harness_gates.yml` + `scripts/ci/check_phase7_eval_gates.py` | `phase-33-ci-governance-enforcement.md` | required checks فاز 7 و subset routing در CI enforce می‌شود. | خروجی gate commandها در AGENTS `[23.5]` |
| guard جدید `learning_eval_case_presence` | `phase-07-learning.md` | تغییرات learning بدون update سناریو/سویت eval اکنون fail می‌شود. | expected-fail command در AGENTS `[23.5]` |

## فایل‌های به‌روزشده
- `Docs/Persian/phases/phase-07-learning.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-18-deterministic-replay.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`
- `Docs/Persian/phases/phase-34-golden-traces-testing.md`

## ملاحظات
- همه به‌روزرسانی‌ها additive هستند.
- ادعاهای PASS به command اجراشده و artifact واقعی متصل شده‌اند.
- جزئیات کامل اجرا در `PHASE7_EVALUATION_HARNESS_AGENTIC_FLOWS_REPORT.md` ثبت شده است.
