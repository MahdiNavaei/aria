# Cursor E2E Blockers Fix Summary

## Scope
Implemented targeted code fixes for Cursor-reported blockers only (no full Playwright E2E run).

## Bug #1 WebSocket instability (drops / not connected)
### Fixes
- Hardened WebSocket server send path with safe serialization and oversize payload truncation:
  - `src/aria/api/websocket/server.py`
  - Added `_prepare_ws_message(...)` with size cap + digest fallback.
  - Prevented one bad outbound event from crashing WS loops.
- Added server-side heartbeat loop with ping + pong timeout handling.
- Added structured WS observability logs:
  - `ws_connect`, `ws_disconnect`, `ws_error`
  - includes `session_id`, `session_hash`, `run_id`, `trace_id`, `last_event_type`.
- Added reconnect snapshot behavior:
  - on reconnect to same session, server emits latest lifecycle status snapshot.
- Frontend reconnect hardening:
  - `frontend/src/lib/websocket/connection-manager.ts`
  - bounded reconnect with backoff, deduped reconnect timers
  - no duplicate connect while `CONNECTING`
  - responds to server `ping` with `pong`
  - on disconnect during active run marks UI as `blocked` and logs `connection_lost` event.
- Lifecycle robustness:
  - explicit `start_ack` is emitted only after worker acquisition.
  - synthetic progress step (`executor.accepted`) emitted immediately after `start_ack`.
  - deterministic failure `executor_start_timeout` when worker is not acquired in time.

### Commits
- `2ed5660` fix(ws): stabilize websocket lifecycle, heartbeat, reconnect, and event robustness
- `7ecbc11` test(ws): add websocket integration and serializer coverage

## Bug #2 Upload not automatable (`setInputFiles` gap)
### Fixes
- Added deterministic upload fallback for unsupported automation stacks:
  - `src/aria/adapters/browser/adapter.py`
  - returns `upload_not_supported` with:
    - `error_code: upload_not_supported`
    - `requires_manual_upload: true`
    - explicit user-facing message
- Added explicit missing-file failure:
  - `error_code: upload_file_not_found`

### Commits
- `33b010c` fix(upload): deterministic fallback for unsupported file upload automation
- `465c7d1` test(upload): cover upload capability and manual fallback behavior

## Bug #3 Start acknowledged but no progress/output
### Fixes
- Enforced post-start progress behavior in websocket-run bridge:
  - after `start_ack` server emits progress step (`executor.accepted`) immediately.
  - if executor acquisition stalls: fail with `executor_start_timeout`.
  - if run returns without terminal status: fail with `executor_no_terminal_state`.
- Improved auto-domain routing for web goals:
  - `_resolve_domain(...)` now prefers web domain (`job_apply`) when goal clearly indicates websites/domains (e.g., `digikala.com`, `indeed`).

### Covered by commits
- `2ed5660`
- `7ecbc11`

## Bug #4 `/runs` and `/inbox` pages missing
### Fixes
- Added route aliases to avoid 404 and align with expected navigation names:
  - `frontend/src/app/runs/page.tsx` -> redirects to `/tasks`
  - `frontend/src/app/inbox/page.tsx` -> redirects to `/hitl`

### Commit
- `1947a41` fix(ui): add runs/inbox route aliases to existing pages

## Tests Run
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest -q tests/unit/adapters/test_browser_adapter.py tests/integration/test_websocket.py
```
Result: **43 passed**.

## Minimal Verification Plan (next step, still lightweight)
1. Start backend + frontend locally.
2. Open one task session and submit a tiny goal.
3. Verify WS status progression includes:
   - `connected` -> `start_ack` -> at least one progress event -> terminal status.
4. Force brief disconnect (refresh tab / pause backend for a moment), verify:
   - UI shows reconnecting/blocked (not silent idle drop).
   - reconnect to same session receives recovered status.
5. Trigger one upload action path with unsupported adapter mock/config, verify deterministic `upload_not_supported` outcome.
