# ARIA release preparation checkpoint

## Scope

- Repository: MahdiNavaei/aria
- Base: `4c112fc56b2f5f8b87b862bd8b277e8641905cd3`
- Working branch: `codex/aria-release-prep-2026-12-29`
- This checkpoint adds an authenticated, durable job-draft review flow. It does not submit to a third-party site.
- The branch remains a draft PR against main. No merge, tag, or production release was performed.

## Current capability status

| Capability | Status | Evidence / limitation |
| --- | --- | --- |
| API principal authentication and owner-scoped task/job access | Implemented; targeted tests reported on earlier checkpoint | Auth is derived from configured local API credentials; caller-supplied identity is not trusted. Latest draft-route changes still need a fresh run. |
| WebSocket authentication and browser session reset | Implemented; real Chromium smoke reported on earlier checkpoint | Neutral `aria-v1` is selected; credential is not echoed. Alice/Bob synthetic history isolation was observed on earlier source. |
| Job search, extraction, matching, cover letter | Implemented, runtime-dependent | Provider/model/site behavior varies and remains subject to configuration and integration testing. |
| Job preparation and review | Implemented on this branch; latest source unverified | Owner-bound persisted preview, SHA-256 content/target fingerprint, 10-minute request, one-time approval/rejection, retry reuse, expiry and recovery. Preview approval does not submit anything. |
| External job application submission | Blocked by design in this preview | Service returns `approval_required` before browser initialization. No task-bound submit capability or isolated browser-profile guarantee is wired. |
| Policy wall destination checks | Implemented; targeted source/tests previously reported | Global allowlist and redirect/final target checks; session scope may narrow but not widen policy. Latest branch should be rerun. |
| Vendor bootstrap | Pinning implemented; materialization and compatibility unverified | Exact refs and licenses are documented. Optional integrations are not claimed as available by default. |
| Frontend install/build and basic browser routes | Earlier source passed reported checks | Node 20/npm 10 install, tests/build, and desktop/mobile browser smoke were run at earlier checkpoints; these results do not cover the latest draft-review UI. |
| Local inference, Windows desktop, live third-party sites | Unverified | No supported live model or headed desktop run is evidenced in this environment. |
| Learning admission, durable restart, replay and phase evidence | Partial / gate-specific | Historical reports are not current proof. Each phase gate must pass with current source and real evidence. |

## Latest verification state

- The selected workspace is read-only. A write probe under `/tmp` returned `Read-only file system`; local test/build execution is unavailable here.
- At commit `1dfbafcf85f68cb5faad2f3ac6b08a7930bdc91b`, GitHub Actions showed 14 workflow runs queued or pending; none was confirmed complete at inspection.
- Earlier independent results were scoped to older checkpoints: 50/50 focused backend, 11/11 job-service, 33 frontend tests, and a production frontend build; a Chromium smoke verified authenticated WebSocket handshake and synthetic Alice/Bob history isolation. They do not verify this newer draft flow or stale-HITL fix.
- The recent draft API/UI regression tests exist in source but have not yet run against this exact head.
- Commit objects are unsigned; no signing requirement is waived. Dependency-review and SAST findings require actual passing results and triage.

## Release blockers

1. Run current-head Python/API and frontend tests, clean install/build, and browser tests for draft review, approval replay/expiry, and Alice/Bob isolation.
2. Obtain completed current-head CI results. Triage SAST findings; satisfy signing and dependency-review gates without disabling them.
3. Generate real Phase 10 D8 incident-drill and D9 permission-simulator evidence if still required by the current gate; never fabricate evidence or lower thresholds.
4. Verify fresh vendor materialization, compatibility, and redistribution boundaries.
5. Keep external application submission blocked until exact task/request-bound approval can be consumed by a safe, isolated executor and success is observable.
6. Keep local model inference and headed desktop/platform claims unverified until tested on supported hardware.

