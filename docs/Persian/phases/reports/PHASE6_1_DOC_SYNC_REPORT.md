# PHASE6_1_DOC_SYNC_REPORT.md

## Summary
این گزارش هم‌راستاسازی مستندات پس از Phase 6.1 (Production Hardening for Learning) را ثبت می‌کند.

## Code Change -> Docs Mapping

| Code / Artifact Change | Docs Updated | Reason | Evidence |
|---|---|---|---|
| `src/aria/core/hand/remote_runner.py`, `src/aria/config/tooling_execution.py`, `config/tooling_execution.yaml`, `src/aria/config/settings.py` | `Docs/learning-remote-runner-allowlist-runbook.md`, `Docs/Persian/phases/phase-05-hand.md`, `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md`, `Docs/Persian/phases/phase-10-safety.md` | enforce allowlist + expected identity + prod fail-closed behavior | `tests/integration/test_phase6_1_remote_runner_allowlist.py`, production misconfig gate run |
| `scripts/ci/check_phase6_1_learning_prod_hardening.py`, `scripts/ci/check_phase6_learning_gates.py` | `Docs/ci-required-checks.md`, `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`, `Docs/Persian/phases/phase-09-testing.md` | hard gates for allowlist/signing/probe/break-glass/attribution | gate command outputs in `AGENTS.md [22.6]` |
| Break-glass/signing path (`src/aria/core/learning_artifacts/*` + scripts) | `Docs/learning-signing-rotation-break-glass.md`, `Docs/Persian/phases/phase-07-learning.md`, `Docs/Persian/phases/phase-13-observability.md` | auditable emergency bypass + strict signing discipline | `tests/integration/test_phase6_1_signing_break_glass_audit.py` |
| Sandbox probe gating | `Docs/learning-sandbox-enforcement-probe.md`, `Docs/Persian/phases/phase-10-safety.md` | canary/prod guardrail on runtime sandbox posture | `tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py`, `tests/integration/test_phase6_1_sandbox_probe_paths.py` |
| Threshold tuning proposal pipeline | `Docs/learning-threshold-tuning.md`, `Docs/Persian/phases/phase-07-learning.md`, `Docs/Persian/phases/phase-14-artifacts.md` | deterministic weekly baseline proposal, no auto-apply | `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`, `tests/integration/test_phase6_1_threshold_tuning_pipeline.py` |
| Registry backend and conflict behavior (`src/aria/core/learning_artifacts/backend.py`) | `Docs/learning-registry-migration.md`, `Docs/Persian/phases/phase-14-artifacts.md`, `Docs/Persian/phases/phase-07-learning.md` | deterministic backend parity and optimistic conflict handling | `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`, `tests/integration/test_phase6_1_registry_optimistic_conflict.py` |
| Rollout attribution completeness + legacy backfill (`scripts/learning/backfill_rollout_attribution.py`) | `Docs/Persian/phases/phase-13-observability.md`, `Docs/Persian/phases/phase-14-artifacts.md`, `Docs/Persian/phases/phase-09-testing.md` | close attribution gap for existing event logs and keep strict gate green | backfill run output (`updated_files=4`, `updated_events=14`) + `tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py` |

## Updated Docs
- `PHASE6_1_LEARNING_PROD_HARDENING_REPORT.md`
- `Docs/learning-remote-runner-allowlist-runbook.md`
- `Docs/learning-signing-rotation-break-glass.md`
- `Docs/learning-sandbox-enforcement-probe.md`
- `Docs/learning-threshold-tuning.md`
- `Docs/learning-registry-migration.md`
- `Docs/ci-required-checks.md`
- `Docs/Persian/phases/phase-05-hand.md`
- `Docs/Persian/phases/phase-07-learning.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-14-artifacts.md`
- `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## Verification Snapshot
- Unit phase6.1: 24 passed
- Unit backfill script: 1 passed
- Integration phase6.1: 10 passed
- E2E phase6.1 (opt-in): 1 passed
- Phase6.1 gate: pass=true
- Phase0..5 parity scripts: all pass

## Notes
- هیچ قابلیت موجود حذف یا disable نشده است.
- تغییرات در این فاز additive هستند و مسیرهای strict fail-closed حفظ شده‌اند.
