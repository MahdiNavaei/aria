# ARIA preview: capability and release readiness

This is a checkpoint-specific status report. “Implemented” means code exists; it does not mean the latest branch passed end-to-end tests.

| Area | Status | Evidence still required |
| --- | --- | --- |
| API authentication and owner isolation | Implemented | Re-run current-head tests for missing credentials, two principals, task/history/HITL ownership |
| WebSocket auth and reconnect | Implemented | Current-head browser handshake, reconnect, and stale-session isolation |
| Job search, extraction, matching, cover-letter generation | Implemented with configured dependencies | Provider integration and user-profile ownership checks |
| Draft review | Durable Redis-backed owner/task-bound preview, fingerprint, expiring one-time approve/reject, idempotent retry and recovery | Current-head unit, ASGI, real Redis restart and concurrent-decision tests |
| External application submission | Blocked | Safe per-principal browser context, request-bound approval consumption, and observable success evidence |
| Policy Wall | Implemented; earlier focused suite passed | Current-head red-team and policy tests |
| Vendor bootstrap | Exact pin materialization verified on earlier source | Adapter compatibility and redistribution review |
| Mem0 | Telemetry off by default; configurable local runtime directory; focused checks passed in parent environment | Re-run on final head; independently verify configured integrations’ network behavior |
| Frontend | Earlier clean Node 20/npm 10 install, tests/build and Chromium smoke passed | Re-run current-head clean install/build and draft interaction browser checks |
| Local models, desktop, learning admission, replay and phase reports | Status varies; historical reports are not current proof | Current measured results for each advertised capability |
| Release | Not ready | Current CI, signing, dependency review, SAST triage, official Scorecard evidence, and real D8/D9 evidence if required |

## Current verification boundary

The selected workspace is read-only, so no local test/build execution happened here. Earlier tests and browser checks were on older commits. A real Redis test exposed a missing Lua expiry argument; source has been corrected and a call-contract unit test was added, but real Redis must be rerun on the latest revision. GitHub Actions were queued at a prior checkpoint; no completed workflow result is confirmed for the current head.

The previous README historical test count is not a current result. This preview is not production-ready. Draft approval records review only; no application is submitted to an external site.
