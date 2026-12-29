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

The selected workspace is read-only, so no local test/build execution happened here. Parent’s exact `4a03bc9` evidence covers focused backend and real Redis persistence/concurrency only; the parent’s `c5f40d4` UI evidence covers Node/Vitest/build and Chromium draft review/isolation on synthetic fixtures. Later source edits, including MCP trusted-target enforcement, audit target redaction, and profile conversion correctness, need their own tests. The `8c56b21` parent had 14 queued runs; a later workflow query at `4e5060ba89a8dd607293e87e4ca3a01e87b418b2` returned no associated runs. Subsequent changes only updated checkpoint documentation. No green CI result is confirmed.

The previous README historical test count is not a current result. This preview is not production-ready. Draft approval records review only; no application is submitted to an external site.
