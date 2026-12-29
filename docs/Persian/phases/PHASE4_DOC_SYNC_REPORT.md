# PHASE4_DOC_SYNC_REPORT

## Summary
این گزارش نگاشت تغییرات فنی Phase 4 به اسناد فارسی هم‌راستا را ثبت می‌کند.

## Code Change -> Docs Mapping
| Code change | Docs touched | Reason | Evidence |
|---|---|---|---|
| Input Firewall در Eye (`src/aria/core/policy_wall/input_firewall.py`, `src/aria/core/eye/eye.py`) | `Docs/Persian/phases/phase-04-eye.md` | مستندسازی enforcement قبل از Brain | `tests/unit/core/policy_wall/test_input_firewall.py`, `tests/integration/test_phase4_eye_to_hand_firewall_safe_path.py` |
| Action Firewall در Hand (`src/aria/core/policy_wall/action_firewall.py`, `src/aria/core/hand/executor.py`, `src/aria/core/hand/hand.py`) | `Docs/Persian/phases/phase-05-hand.md` | مستندسازی gate قبل از execute | `tests/unit/core/policy_wall/test_action_firewall.py`, `tests/unit/core/policy_wall/test_captcha_policy.py` |
| ماتریس تست‌های Phase4 | `Docs/Persian/phases/phase-09-testing.md` | پوشش test readiness | unit=29 pass, integration=5 pass, e2e=2 pass |
| Shared Redaction fail-closed (`src/aria/core/security/redaction.py`, `src/aria/adapters/kafka/event_bus.py`, `src/aria/utils/logging.py`) | `Docs/Persian/phases/phase-10-safety.md` | جلوگیری از نشت PII/secrets در مرز خروجی | `tests/unit/core/security/test_redaction_fail_closed.py`, `tests/integration/test_phase4_teacher_judge_payload_redaction.py` |
| MCP policy/audit wiring (`src/aria/api/routes/mcp.py`) | `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` | enforce policy و trail قابل audit برای connect/disconnect/call | `tests/integration/test_phase4_unknown_mcp_requires_user.py`, `tests/integration/test_phase4_permission_denied_audit.py` |
| Supply-chain/security gates workflow | `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` | required checks جدید Phase4 | `.github/workflows/phase4_security_wall_gates.yml`, `scripts/ci/check_phase4_security_gates.py` |
| Observability + parity | `Docs/Persian/phases/phase-13-observability.md` | هم‌راستاسازی telemetry و required-check parity | parity scripts all `pass=true` |

## Commands Used
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/core/policy_wall tests/unit/core/security/test_redaction_fail_closed.py tests/unit/scripts/test_phase4_security_gate_scripts.py tests/unit/core/test_hand_executor.py tests/unit/adapters/test_kafka_event_bus.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase4_eye_to_hand_firewall_safe_path.py tests/integration/test_phase4_unknown_mcp_requires_user.py tests/integration/test_phase4_permission_denied_audit.py tests/integration/test_phase4_teacher_judge_payload_redaction.py tests/integration/test_phase4_replay_cannot_bypass_policy.py -q
$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase4_allowlisted_web_flow.py tests/e2e/test_phase4_blocked_domain_or_path_flow.py -q -m e2e
.\.venv\Scripts\python.exe scripts/ci/check_phase4_security_gates.py --repo-root .
$env:ARIA_SIGNING_KEY_REF='local-test-key'; .\.venv\Scripts\python.exe scripts/ci/check_phase4_security_gates.py --repo-root .
```

## Outcome
- Docs sync completed for all aligned Phase 4 files.
- All updated docs now include `Reality Findings`, `What changed in Phase 4`, and `Risks / Mitigations` sections.
