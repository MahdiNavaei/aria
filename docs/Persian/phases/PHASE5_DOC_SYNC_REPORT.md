# PHASE5_DOC_SYNC_REPORT.md

## Summary
این گزارش mapping هم‌راستاسازی مستندات فارسی پس از پیاده‌سازی Phase 5 (Tooling & Sandbox Evidence) را ثبت می‌کند.

## Code Change -> Docs Mapping

| Code/Artifact Change | Docs Updated | Reason |
|---|---|---|
| `src/aria/core/hand/evidence_pack.py`, `src/aria/core/hand/adapter_contract.py`, `contracts/execution_evidence/v1/schema.json` | `Docs/Persian/phases/phase-05-hand.md` | افزودن قرارداد Evidence Pack و الزام proof-of-action در مرز Hand |
| `src/aria/core/hand/sandbox.py`, `config/tooling_execution.yaml` | `Docs/Persian/phases/phase-10-safety.md` | مستندسازی sandbox fail-closed، path/network controls و safe-stop behavior |
| `src/aria/core/hand/trust_score.py`, `src/aria/core/hand/executor.py` | `Docs/Persian/phases/phase-05-hand.md`, `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` | هم‌راستاسازی trust-score enforcement برای tooling/MCP |
| `src/aria/core/hand/remote_runner.py`, `tests/integration/test_phase5_remote_runner_isolation.py` | `Docs/Persian/phases/phase-05-hand.md`, `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` | مستندسازی delegation ایزوله و evidence linkage در remote runner |
| `src/aria/core/hand/telemetry.py`, `src/aria/core/hand/executor.py` | `Docs/Persian/phases/phase-13-observability.md` | اضافه‌شدن event codeهای telemetry برای sandbox/trust/remote/evidence |
| `.github/workflows/phase5_tooling_sandbox_gates.yml`, `scripts/ci/check_phase5_tooling_gates.py`, `scripts/ci/check_secret_scan_dual_layer.py`, `scripts/ci/check_openssf_scorecard.py` | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | هم‌راستاسازی required gates و strict signing/security checks |
| `tests/unit/core/hand/test_*_phase5.py`, `tests/integration/test_phase5_*.py`, `tests/e2e/test_phase5_*.py` | `Docs/Persian/phases/phase-09-testing.md` | ثبت ماتریس تست Phase5 و شواهد PASS |

## Updated Persian Docs
- `Docs/Persian/phases/phase-05-hand.md`
- `Docs/Persian/phases/phase-09-testing.md`
- `Docs/Persian/phases/phase-10-safety.md`
- `Docs/Persian/phases/phase-13-observability.md`
- `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md`
- `Docs/Persian/phases/phase-33-ci-governance-enforcement.md`

## Evidence Links
- Phase report: `PHASE5_TOOLING_SANDBOX_EVIDENCE_REPORT.md`
- AGENTS execution trail: `AGENTS.md` sections `[20.0]` تا `[20.6]`
- Security artifacts:
  - `outputs/security/sbom.json`
  - `outputs/security/provenance.json`

## Notes
- هیچ capability موجود حذف یا disable نشده است.
- تمام تغییرات Phase5 additive بوده و با parity checks فازهای قبلی validate شده‌اند.
