# Phase 04 - Section 2: Auto-Expire Policy Validation

Generated: 2026-02-20

## Risk-Level Mapping Table
| Level | Detector Action | Auto-Approve Allowed | Expected Final Behavior |
| --- | --- | --- | --- |
| low | allow | yes | continue |
| medium | confirm or log (with user auto-approve) | limited | confirm/log, no unsafe bypass |
| high | require_human | no | HITL required |
| critical | block | no | blocked |

## Expiry Resolution Table
| Condition | Stored HITL State | Event | Final Resolution |
| --- | --- | --- | --- |
| timeout worker expires pending | `status=expired` | `hitl.expired` then `session.ended` | failed |
| node timeout without response | `status=expired` | `hitl.expired` | failed terminal path |
| late response after expiry | unchanged (`expired`) | no state overwrite | ignored |

## Fix Applied
Issue: high-risk actions could be auto-confirmed when `auto_approve=true` and `domain=job_apply`.

Patch:
- `src/aria/core/safety/risk_detector.py`
- `RiskLevel.HIGH` now always returns `RiskAction.REQUIRE_HUMAN`.

Validation:
- `tests/unit/test_risk_detector.py`
- `tests/integration/test_safety_integration.py::test_safety_gate_integration_high_risk`
- `Docs/Persian/QA/report/phase-04-safety-suite-fix-3.txt`

## Policy Validation Result
- Medium risk behavior: PASS
- High risk safe-fail behavior: PASS
- Low risk auto-approve behavior: PASS
- No auto-approve for unsafe action: PASS
