# MCP Bootstrap Summary

## What changed
- MCP endpoint is now configurable with a single preferred knob: `ARIA_MCP_ENDPOINT`.
- MCP transport supports both `stdio` and `http` resolution paths.
- Default resolution is now runnable by discovery:
  - `node tools/cursor-mcp-server.js` (preferred wrapper)
  - fallback: `node vendor/mcp-playwright/dist/index.js`
- Missing legacy command/script no longer stays vague `MCP_PORT_CLOSED`; it now returns deterministic errors like:
  - `MCP_SCRIPT_MISSING`
  - `MCP_COMMAND_NOT_FOUND`
- MCP status diagnostics now expose actionable fields consistently:
  - `endpoint`
  - `start_command_hint`
  - `last_error_code`
  - `last_error_message`
  - `retry_hint`

## Endpoint resolution order
1. Explicit API payload (`/api/mcp/connect`):
   - `endpoint` or `command`
2. Environment overrides:
   - `ARIA_MCP_ENDPOINT` (preferred)
   - `ARIA_MCP_TRANSPORT`, `ARIA_MCP_PORT`
   - `ARIA_MCP_CMD`, `ARIA_MCP_ARGS`
3. Config (`settings.mcp.*`)
4. Default:
   - `stdio://cursor-mcp-server` (resolved to real command via discovery)

## New env/config controls
- `ARIA_MCP_ENDPOINT`
  - examples:
    - `stdio://node tools/cursor-mcp-server.js`
    - `stdio://node vendor/mcp-playwright/dist/index.js --stdio`
    - `http://127.0.0.1:8931`
- `ARIA_MCP_TRANSPORT` = `stdio|http`
- `ARIA_MCP_PORT` (default `8931`)
- `ARIA_MCP_CMD` + `ARIA_MCP_ARGS`
- `ARIA_MCP_CONNECT_TIMEOUT_SECONDS`

## Wrapper script
- Added: `tools/cursor-mcp-server.js`
- Purpose:
  - stable repo-local command for MCP startup
  - launches vendor MCP server without editing `vendor/`
  - supports `--probe` for lightweight diagnostics

## Manual start commands
- Preferred:
  - `node tools/cursor-mcp-server.js`
- Alternative direct vendor fallback:
  - `node vendor/mcp-playwright/dist/index.js`

## How to verify quickly (no full E2E)
1. Backend running.
2. Call `GET /api/mcp/status` and confirm diagnostics include real `endpoint` and `start_command_hint`.
3. Trigger connect via UI Settings MCP panel or:
   - `POST /api/mcp/connect` with `{"server_name":"cursor"}` (defaults now resolved server-side).
4. Confirm `GET /api/mcp/status` shows `status=connected` and non-empty `connected_servers`.
5. In dashboard health, `mcp_details` should match the same actionable diagnostics.

## Tests added/exercised
- Unit:
  - endpoint resolver default/fallback/missing cases
  - error mapping (`MCP_COMMAND_NOT_FOUND`, `MCP_SCRIPT_MISSING`, `MCP_PORT_CLOSED`, …)
- Integration-ish:
  - `/api/mcp/status` diagnostic fields
  - wrapper `--probe` contract
  - existing websocket/domain gating paths remain passing
