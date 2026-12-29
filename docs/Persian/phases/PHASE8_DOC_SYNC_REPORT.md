# PHASE8_DOC_SYNC_REPORT

## خلاصه
این گزارش نگاشت تغییرات Phase8 را به اسناد به‌روزشده نشان می‌دهد تا ردپای اجرایی-مستندی کامل بماند.

## نگاشت تغییرات کد/آرتیفکت به مستندات
| تغییر کد/آرتیفکت | سندهای آپدیت‌شده | دلیل | شواهد |
|---|---|---|---|
| `src/aria/core/reliability/metrics.py` | `Docs/observability/telemetry-contract.md`, `Docs/observability/dashboards.md`, `Docs/ops/slo.md` | استانداردسازی metric taxonomy و اتصال به SLO/dashboard | `tests/unit/core/reliability/test_phase8_metrics.py` |
| `src/aria/core/teacher_judge/pipeline.py` | `Docs/observability/telemetry-contract.md`, `Docs/ops/soak-plan.md` | پوشش latency/token/cost drift برای Teacher/Judge | `tests/integration/test_phase8_metric_emission_sanity.py` |
| `src/aria/adapters/kafka/consumer.py` + propagation | `Docs/observability/telemetry-contract.md`, `Docs/ops/run-debugging-playbook.md` | تضمین correlation روی Kafka boundary در triage | `tests/integration/test_phase8_trace_context_kafka_boundary.py` |
| `observability/dashboards/*.json` | `Docs/observability/dashboards.md` | تعریف کاربرد عملیاتی هر dashboard | `observability/evidence/phase8/dashboard_checksums.json` |
| `observability/alerts/phase8_alerts.yml` | `Docs/ops/alerting.md`, `Docs/ops/runbooks/*.md` | alertهای actionable با runbook/dashboard link | `observability/evidence/phase8/alert_lint.json` |
| `observability/soak/*.json` | `Docs/ops/soak-plan.md` | ساختار گزارش soak قابل‌اعتبارسنجی | `scripts/ci/check_phase8_ops_gates.py` |
| `scripts/ci/check_telemetry_contract.py` | `Docs/observability/telemetry-contract.md` | enforce قراردادی در CI | `observability/evidence/phase8/telemetry_contract_check.json` |
| `scripts/ci/check_phase8_ops_gates.py` + workflow | `Docs/ci-required-checks.md` | ثبت check nameهای پایدار فاز ۸ | `tests/unit/scripts/test_phase8_ops_gate_scripts.py` |

## phase docs فارسی همگام‌شده
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-32-observability-completion.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## ملاحظات
- sync به‌صورت additive انجام شد.
- هیچ capability حذف/disable نشده است.
