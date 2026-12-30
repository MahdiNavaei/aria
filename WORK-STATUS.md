# ARIA release preparation checkpoint

## Scope

- Repository: MahdiNavaei/aria
- Base: `4c112fc56b2f5f8b87b862bd8b277e8641905cd3`
- Branch: `codex/aria-release-prep-2026-12-29`
- The branch remains an open draft PR against main. No merge, tag, or release was performed.
- The new job flow produces an owner-bound candidate preview. It does not submit to third-party sites.

## Capability status

| Capability | Status | Evidence and limitation |
| --- | --- | --- |
| Principal authentication and owner-scoped APIs | Implemented | Auth derives from configured local API credentials. Targeted tests and a 14/14 ASGI synthetic-principal route harness passed on an earlier checkpoint. Latest edits need rerun. |
| Browser WebSocket auth and same-tab account isolation | Implemented | On an earlier checkpoint, Chromium negotiated neutral `aria-v1`; synthetic Alice/Bob history was isolated on desktop and mobile. Latest edits need rerun. |
| Search, extraction, matching, cover-letter generation | Implemented with configured dependencies | Provider and model availability varies. No production provider claim is made here. |
| Job draft review | Implemented in source; latest version unverified | Durable Redis-backed preview, exact target/content fingerprint, 10-minute one-time decision, owner/request binding, retry reuse, expiry, and recovery. Generic HTTP/WS HITL paths are blocked for these drafts; superseded drafts are rejected. Approval means preview reviewed only. |
| External job submission | Blocked | The apply service exits with `approval_required` before browser initialization. No isolated per-principal browser executor or observable successful submission path is connected. |
| Policy Wall and destination checks | Implemented; earlier tests passed | Server allowlist, untrusted metadata handling, redirects/final URL checks, and red-team corpus were tested on earlier source. Latest branch needs rerun. |
| Vendor bootstrap | Materialization verified; adapter compatibility not verified | On an earlier checkpoint, four pinned upstream revisions materialized twice, 21 ARIA extension files stayed byte-identical, license files were present, and `check_vendor_pinning.py --require-materialized` passed. AIHawk adapter compatibility is unverified; Skyvern is AGPL-3.0 and is not redistributed. |
| Mem0 privacy defaults | Implemented and locally verified on parent’s writable environment | Telemetry defaults off before import; runtime data directory is configurable. 12 helper/episodic/semantic tests passed; upstream Mem0 import was verified with telemetry false and local runtime storage. This is not a claim that configured models never make network requests. |
| Frontend dashboard and draft UI | Implemented; current-head verification pending | Earlier Node 20/npm 10 install, tests/build, and browser smoke do not cover latest UI changes. |
| Local inference, supported desktop platforms, learning admission and phase evidence | Partial / unverified | Historical reports and component presence are not current end-to-end proof. |
| Release gates | Not complete | Signing, dependency review, SAST triage, real D8/D9 evidence if still required, and current-head checks remain open. |

## Verification record

- The selected workspace is read-only, so no local tests/builds ran in this thread. Parent independently tested prior exact checkpoints in a writable environment.
- On exact backend checkpoint `4a03bc9`, parent reported 40/40 focused backend tests and 10/10 real FastAPI + Redis 7.2.4 route checks. Coverage included idempotent retry, mismatched fingerprint, cross-owner denial, generic HITL bypass, superseded review, concurrent decisions (`200` and `409`), and recovery in a new process. A separate Redis AOF daemon restart recovered `approved_preview` with `submitted=false`. This does not validate later commits.
- On the UI batch based on `c5f40d4`, parent reported 30 Node tests, 7 Vitest tests, and a production Next.js build passing. Chromium with real Redis and synthetic profile/job fixtures verified desktop/mobile preview review and same-tab Alice/Bob isolation; Persian RTL/mobile approval also passed. No third-party application was submitted. These results do not validate later MCP/profile-source edits.
- The current source includes catalog-bound MCP connect targets and a profile conversion fix that preserves unknown country/sponsorship values and maps education to the actual core schema. MCP audit events now omit configured command/endpoint values, with a focused regression added; these latest edits are unverified by tests here.
- At `8c56b21`, 14 GitHub Actions runs were queued. A later workflow query at `4e5060ba89a8dd607293e87e4ca3a01e87b418b2` returned no associated runs; the subsequent changes only updated checkpoint documentation. No green CI result is confirmed.
- The parent’s official OpenSSF Scorecard lookup returned 404 for all four pinned upstream repos; this is missing evidence, not a score of zero and not a pass. The Phase 5 gate still fails its Scorecard evidence requirement.
- Commit objects are unsigned. No signing or dependency-review control was waived.
- Parent’s five-file current-tree privacy cleanup preserved reported counts/outcomes and removed personal resume paths and raw identity examples from those files; Git history was not rewritten.

## Release blockers

1. Run focused Python/API including MCP audit-redaction tests, Redis approval/restart/concurrency, and current frontend tests/build on the exact final branch head.
2. Re-run current-head real-browser draft approval, replay/expiry, reconnect, and Alice/Bob isolation.
3. Obtain completed CI results. Triage SAST findings and satisfy signing and dependency review without disabling gates.
4. Resolve missing OpenSSF Scorecard evidence through a trusted scan at pinned revisions or an explicitly approved evidence policy; do not invent scores.
5. Regenerate real Phase 10 D8 incident-drill and D9 permission-simulator evidence if current gates require them.
6. Verify adapter compatibility and redistribution boundaries for each vendor pin.
7. Keep real application submission blocked until request-bound approval can be consumed in an isolated executor and destination success is observable.
8. Verify local model inference and headed platform behavior before asserting support.
