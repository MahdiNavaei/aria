# MCP Browser Timeout Fix Summary

## Root Causes Found
- MCP browser tool calls (`playwright_navigate`, `playwright_screenshot`) had no explicit client-side timeout budget in ARIA; backend could wait indefinitely when vendor call stalled.
- Tool-call failures were not mapped to deterministic MCP error codes, so upstream/UI got generic errors.
- Status diagnostics lacked per-tool failure introspection and endpoint ambiguity remained (`configured` vs `resolved`).

## What Changed

### 1) Explicit MCP tool-call timeouts + deterministic errors
- Added MCP config knobs:
  - `ARIA_MCP_TOOL_TIMEOUT_MS` (default `20000`)
  - `ARIA_MCP_NAV_TIMEOUT_MS` (default `30000`)
  - `ARIA_MCP_SCREENSHOT_TIMEOUT_MS` (default `30000`)
  - `ARIA_MCP_CONNECT_TIMEOUT_MS` (default `10000`, backward-compatible with `ARIA_MCP_CONNECT_TIMEOUT_SECONDS`)
- `src/aria/core/mcp/client.py` now applies per-tool timeboxing:
  - navigate -> nav timeout
  - screenshot -> screenshot timeout
  - all others -> generic tool timeout
- Added typed `MCPToolError` and deterministic code mapping:
  - `MCP_TOOL_TIMEOUT`
  - `MCP_TOOL_NAVIGATION_FAILED`
  - `MCP_TOOL_SCREENSHOT_FAILED`
  - `MCP_TOOL_PROTOCOL_ERROR`

### 2) Structured logs for each MCP invocation
- `mcp_tool_call_start` / `mcp_tool_call_end` / `mcp_tool_call_error` emitted with:
  - `tool_name`, `method`, `run_id`, `step_id`, `trace_id`
  - `timeout_budget_ms`, `elapsed_ms`, `args_size`
  - `redacted_flags` (no raw args logged)
  - `error_code` on failure

### 3) MCP status introspection improvements
- `get_health_snapshot()` now includes:
  - `configured_endpoint`
  - `resolved_endpoint`
  - `transport`
  - `last_mcp_tool_failure` (tool/error/timestamp/hint/run/step/trace)
- `/api/mcp/call` now returns deterministic error payloads for typed MCP tool failures.

### 4) Endpoint reporting clarity
- Endpoint resolver now carries both configured and resolved endpoint values.
- Diagnostics continue exposing `endpoint` for compatibility, now equivalent to `resolved_endpoint`.

### 5) Optional MCP implementation selection (wrapper-only, no vendor edits)
- `tools/cursor-mcp-server.js` now supports:
  - `ARIA_MCP_IMPL=mcp-playwright|playwright-mcp`
  - `ARIA_MCP_FALLBACK_IMPL=...`
  - existing `ARIA_MCP_VENDOR_ENTRY` override
- Probe output now reports implementation selection fields (`configuredImpl`, `resolvedImpl`, `fallbackUsed`).

### 6) Quick self-check command
- Added: `tools/mcp_browser_self_check.py`
- Runs a minimal MCP smoke (connect -> navigate `about:blank` -> screenshot call) with deterministic JSON output and exit code.

## Tests Added/Updated
- `tests/unit/mcp/test_client.py`
  - timeout typed failure + last failure persistence
  - deterministic tool error mapping
  - connect timeout ms precedence
  - health snapshot fields
- `tests/unit/mcp/test_endpoint_resolution.py`
  - configured endpoint assertions
- `tests/integration/test_api.py`
  - `/api/mcp/call` deterministic timeout payload
  - diagnostics fields coverage
- `tests/integration/test_mcp_wrapper_probe.py`
  - probe fields + impl selection behavior
- `tests/integration/test_mcp_browser_smoke.py`
  - minimal browser MCP smoke path with deterministic failure assertions

## How To Run
- Unit + integration (targeted):
  - `PYTHONPATH=src .venv\Scripts\python.exe -m pytest -q tests/unit/mcp/test_endpoint_resolution.py tests/unit/mcp/test_client.py tests/integration/test_api.py tests/integration/test_mcp_wrapper_probe.py tests/integration/test_mcp_browser_smoke.py`
- Quick tool-level smoke command:
  - `PYTHONPATH=src .venv\Scripts\python.exe tools/mcp_browser_self_check.py --timeout-ms 10000`

## Expected Cursor Interpretation of `/api/mcp/status`
- Use diagnostics fields:
  - `configured_endpoint`: what config requested
  - `resolved_endpoint`: actual endpoint/command used
  - `transport`: `stdio|http`
  - `last_mcp_tool_failure`: latest actionable tool error (if any)
- When tool hangs/timeouts occur, expect deterministic codes (e.g., `MCP_TOOL_TIMEOUT`) instead of generic/blank states.
