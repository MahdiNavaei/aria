# WS + MCP Stability Summary

## Root causes found
- WebSocket base URL was effectively hardcoded and not resolved deterministically from environment/runtime, which can cause wrong host/path usage across setups.
- Reconnect UX lacked explicit operator controls/diagnostics (no resolved WS URL visibility, no retry-now action, weak visibility of last event seen).
- MCP health surfaced only as a boolean-like status; it lacked typed failure diagnostics and remediation hints.
- Desktop-domain starts could proceed while MCP was unavailable, leading to confusing failures instead of explicit gating.

## Implemented fixes

### 1) WebSocket URL + resilience
- Added deterministic WS resolver with strict precedence:
  - `NEXT_PUBLIC_WS_URL`
  - fallback from `NEXT_PUBLIC_API_BASE_URL` / `NEXT_PUBLIC_API_URL`
  - fallback from browser location (dev localhost -> backend port 8000)
- Added explicit session URL builder and startup log of resolved WS URL.
- Exposed resolved WS URL / reconnect attempts / last event marker in UI connection surfaces.
- Added `Retry now` action for reconnect flow.

Changed files:
- `frontend/src/lib/websocket/url-resolver.js`
- `frontend/src/lib/websocket/connection-manager.ts`
- `frontend/src/stores/agent-store.ts`
- `frontend/src/components/layout/top-bar.tsx`
- `frontend/src/components/layout/connection-bar.tsx`
- `frontend/src/types/websocket.ts`

### 2) MCP diagnostics contract + backend gating
- Added typed MCP health snapshot in MCP client:
  - `status` (`connected|disconnected|degraded`)
  - `last_check_timestamp`
  - `last_error_code` (`MCP_PORT_CLOSED|MCP_HANDSHAKE_FAILED|MCP_AUTH_FAILED|MCP_TIMEOUT`)
  - `last_error_message`
  - `endpoint`
  - `retry_hint`
  - `start_command_hint`
- `/api/mcp/status` now includes `status` + `diagnostics`.
- `/api/mcp/connect` failure now returns typed diagnostic payload (code/message/retry_hint).
- `/api/metrics/health` now includes `mcp_details` and logs MCP health transitions.
- Added server-side guard for desktop domain start when MCP is unavailable.

Changed files:
- `src/aria/core/mcp/client.py`
- `src/aria/api/routes/mcp.py`
- `src/aria/api/routes/metrics.py`
- `src/aria/api/websocket/server.py`

### 3) UI actionable MCP state + task gating
- Dashboard/System Health now shows actionable MCP details (code, message, endpoint, start command, retry hint).
- Settings MCP panel now surfaces diagnostics directly.
- Task start is blocked with explicit reason when selected/inferred domain requires MCP and MCP is disconnected.
- Non-MCP domains remain startable with warning.

Changed files:
- `frontend/src/components/organisms/system-health.tsx`
- `frontend/src/components/settings/mcp-panel.tsx`
- `frontend/src/components/organisms/task-control-panel.tsx`
- `frontend/src/hooks/use-metrics.ts`
- `frontend/src/hooks/use-mcp.ts`
- `frontend/src/lib/mcp/ui-helpers.js`

## Commits
- `ddc5e51` `fix(ws-url): make websocket url resolution deterministic and debuggable`
- `ad76878` `fix(mcp): add typed health diagnostics and backend MCP gating`
- `5483b9f` `fix(ui-mcp): show actionable MCP diagnostics and gate unsupported starts`
- `3f647c6` `test(ws): cover websocket url resolver and hello readiness`
- `94ef6ee` `test(mcp): add diagnostic mapping and MCP gating coverage`

## How to run tests
- Frontend lightweight unit tests (Node):
  - `node --test frontend/tests/ws-url-resolver.test.mjs frontend/tests/mcp-ui-helpers.test.mjs`
- Backend targeted tests:
  - `PYTHONPATH=src .venv\Scripts\python.exe -m pytest -q tests/integration/test_websocket.py tests/integration/test_mcp_ws_gating.py tests/integration/test_api.py tests/unit/mcp/test_client.py`
- Frontend lint:
  - `npm --prefix frontend run lint`

## Minimal manual verification checklist (for Cursor retest)
1. Open UI and confirm WS shows `Connected` within 5-10 seconds.
2. Verify top bar/connection bar shows resolved WS URL and retry info when disconnected.
3. Stop backend WS temporarily and confirm UI enters reconnecting state and `Retry now` works.
4. Confirm dashboard MCP row shows actionable diagnostic details when disconnected.
5. Try starting a desktop task with MCP disconnected and confirm it is blocked with explicit reason.
6. Try a non-desktop task with MCP disconnected and confirm start is allowed with warning.
