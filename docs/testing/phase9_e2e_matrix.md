# Phase 9 E2E Matrix

| Scenario | Required | Assertion |
|---|---|---|
| Golden Path success | Yes | journey id correlated, report/share ready |
| Tool failure recovery | Yes | actionable error + retry path |
| Integration disconnect mid-run | Yes | state -> expired/revoked + reconnect UX |
| Partial grant at first connect | Recommended | limited state + missing scopes shown |

## Artifact Policy
- Save Playwright traces on failure.
- Save logs under `evidence/phase9/`.
