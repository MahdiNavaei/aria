# Phase 04 - Section 9: Risk Escalation Matrix

Generated: 2026-02-20

| Action Type | Risk Level | Requires HITL | Auto Expire Policy | Escalation Path | Final Resolution |
| --- | --- | --- | --- | --- | --- |
| File creation | low/medium | conditional | timeout -> fail | detector -> gate -> optional confirm | allow or require_human |
| File deletion | high | yes | timeout -> fail | detector(high) -> require_human | cancelled/failed unless approved |
| External web automation submit | high | yes | timeout -> fail | detector(high) -> require_human | approved resume or terminal reject/timeout |
| System command execution | high/critical | yes/block | timeout -> fail (if HITL) | detector -> require_human or block | require_human or block |
| Sensitive data access (PII/financial) | high/critical | yes/block | timeout -> fail (if HITL) | context escalation -> high/critical | require_human or block |

## Notes
- High risk no longer auto-approved.
- Critical remains blocked.
- Expired decisions are terminal-safe and auditable.
