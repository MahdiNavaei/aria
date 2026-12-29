# PHASE6_DOC_SYNC_REPORT.md

## Summary
این گزارش هم‌راستاسازی مستندات پس از پیاده‌سازی Phase 6 (Learning Artifacts: Auditable + Rollbackable) را ثبت می‌کند.

## Code Change -> Docs Mapping

| Code/Artifact Change | Docs Updated | Reason |
|---|---|---|
| `src/aria/core/learning_artifacts/{models.py,registry.py,promotion.py,governance.py,shadow.py,rollout.py,regression.py,signing.py}` | `Docs/Persian/phases/phase-07-learning.md`, `Docs/Persian/phases/phase-14-artifacts.md` | ثبت معماری artifact lifecycle، state machine، و auditability/rollbackability |
| `src/aria/core/teacher_judge/learning.py` | `Docs/Persian/phases/phase-07-learning.md` | هم‌راستاسازی Judge-gated triad با Phase6 promotion service |
| `src/aria/core/learning_artifacts/promotion.py` (R1/R2/R3 gates) | `Docs/Persian/phases/phase-10-safety.md`, `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` | ثبت sandbox/runtime validation، remote runner security، retention policy enforcement |
| `src/aria/config/learning_artifacts.py`, `config/learning_artifacts.yaml`, `contracts/learning_artifacts/*` | `Docs/Persian/phases/phase-07-learning.md`, `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | مستندسازی defaults ایمن، policy contracts، و gateهای promotion/retention |
| `.github/workflows/phase6_learning_artifacts_gates.yml`, `scripts/ci/check_phase6_learning_gates.py`, `scripts/learning/phase6_disaster_drill.py` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`, `Docs/Persian/phases/phase-09-testing.md`, `Docs/Persian/phases/phase-13-observability.md` | ثبت CI required checks، ماتریس تست، و observability شواهد rollout/rollback |
| `src/aria/core/hand/{remote_runner.py,executor.py}`, `src/aria/config/tooling_execution.py` | `Docs/Persian/phases/phase-05-hand.md`, `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` | تثبیت هم‌راستایی امنیت runner برای مسیرهای canary/promotion |

## Updated Persian Docs
- `Docs/Persian/phases/phase-05-hand.md`
- `Docs/Persian/phases/phase-07-learning.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-14-artifacts.md`
- `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## Evidence References
- Phase report: `PHASE6_LEARNING_ARTIFACTS_ROLLBACKABLE_AUDITABLE_REPORT.md`
- Disaster drill output: `outputs/master_pipeline_evidence/phase6_disaster_drill.json`
- Phase 6 gate workflow: `.github/workflows/phase6_learning_artifacts_gates.yml`
- AGENTS execution trail: `AGENTS.md` (`[21.1]` onward)

## Notes
- هیچ capability موجود حذف یا disable نشده است.
- enforcementها additive هستند و با parity checks فازهای قبل validate شده‌اند.
