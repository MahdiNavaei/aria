# ARIA preview: capability and release readiness

This file describes the current release-preparation branch, not a general guarantee for every configuration or deployment. “Implemented” means code exists; it does not mean the behavior passed current-head end-to-end verification.

| Area | Current status | Evidence required before release |
| --- | --- | --- |
| API authentication and owner isolation | Implemented in branch | Current-head API integration tests with separate principals and missing/invalid credentials |
| WebSocket auth and reconnect | Implemented in branch | Current-head real-browser handshake, reconnect, and stale-session tests |
| Job search, extraction, matching, profile-based draft | Implemented with configured dependencies | Provider integration checks and profile ownership tests |
| Draft review | Persisted owner/task-bound preview with target/content fingerprint, expiring one-time approve/reject, and retry reuse | Run new API contract tests, restart/recovery tests, and concurrent decision tests at current head |
| External job submission | Blocked | Requires safe isolated browser context, request-bound approval consumption, and observable destination success evidence |
| Destination policy | Server allowlist and redirect/final target checks implemented | Run current-head red-team and policy suite; independently verify metadata cannot widen scope |
| Vendor bootstrap | Exact source pins and bootstrap checks implemented | Fresh clone/materialization test plus compatibility and redistribution review |
| UI | Dashboard and draft review controls implemented | Current-head clean npm install/build and real desktop/mobile browser testing |
| Multilingual, local models, desktop, learning admission, event replay | Components and historical reports exist; current end-to-end status varies | Report source paths and current measured gates before asserting support |
| Release gates | Not complete | Completed CI, signing, dependency review, SAST triage, real D8/D9 evidence if required |

## Verification boundaries

Earlier checks on prior commits covered focused backend tests, frontend tests/build, and a synthetic Chromium auth/session-isolation smoke. They are not evidence for later changes. At the latest recorded inspection, 14 GitHub Actions runs for the branch were queued or pending, with no completed result confirmed. The selected environment is read-only, so no local tests or builds could run here.

The root README's previous historical test counts are not a current result. This preview must not be described as production-ready. No application was submitted to a real third-party service.
