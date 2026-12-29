# MCP Status + NPX Fix Summary

## What Changed

### 1) `/api/mcp/status` now always returns new diagnostics fields
- Updated `src/aria/api/routes/mcp.py` to normalize diagnostics payloads even when underlying snapshot is legacy/incomplete.
- Added normalization rules:
  - `configured_endpoint`: raw configured endpoint (or best fallback)
  - `resolved_endpoint`: fully resolved endpoint/command
  - `endpoint`: compatibility alias to `resolved_endpoint`
  - `transport`: normalized to `stdio|http`
  - `last_mcp_tool_failure`: always present (nullable)
- Kept legacy keys for compatibility (`status`, `last_error_code`, `retry_hint`, `start_command_hint`, ...).
- Canonicalized `start_command_hint` to: `node tools/cursor-mcp-server.js` when cursor wrapper is used.
- Also handles ambiguous legacy `endpoint="stdio://node"` by resolving to a concrete endpoint.

### 2) Wrapper PATH hardening for Windows `npx` resolution
- Updated `tools/cursor-mcp-server.js`:
  - Prepend Node directory (`dirname(process.execPath)`) to PATH before spawning vendor MCP.
  - Also prepend `%APPDATA%\\npm` on Windows.
  - Deduplicate PATH entries deterministically.
- Added probe/runtime diagnostics fields:
  - `pathKey`, `nodeDir`, `pathPatched`, `npxAvailable`, `npxExecutable`
  - deterministic `diagnostic_code`/`diagnostic_hint` for missing npx in probe.

### 3) Deterministic install-failure diagnostics
- Wrapper now detects install-related failures from vendor stderr and emits deterministic diagnostics:
  - `NPM_NPX_NOT_FOUND`
  - `PLAYWRIGHT_INSTALL_FAILED`
- Added optional diagnostics sink file via `--diagnostics-file` / `ARIA_MCP_DIAGNOSTICS_FILE`.

### 4) Self-check diagnostics now persist actionable warnings
- Updated `tools/mcp_browser_self_check.py`:
  - Writes structured output to `outputs/mcp_self_check_diagnostics.json` (or `--diagnostics-path`).
  - Captures wrapper probe + runtime wrapper diagnostics.
  - Includes warning entries when install/npx diagnostics occur.
  - No silent pass anymore when ENOENT diagnostics are emitted: warnings are explicitly present in output JSON.

## Tests Added/Updated
- `tests/integration/test_api.py`
  - Added legacy-snapshot normalization test for `/api/mcp/status`.
  - Asserts presence of new diagnostics keys.
- `tests/integration/test_mcp_wrapper_probe.py`
  - Asserts PATH/npx probe fields.
  - Added deterministic missing-npx mapping test (`NPM_NPX_NOT_FOUND`) via test hook.
- Existing browser smoke integration still passes:
  - `tests/integration/test_mcp_browser_smoke.py`

## How To Verify

### A) Verify `/api/mcp/status` new fields
Run:
```bash
PYTHONPATH=src .venv\\Scripts\\python.exe - <<'PY'
from fastapi.testclient import TestClient
from aria.api.main import app
c = TestClient(app)
r = c.get('/api/mcp/status')
print(r.status_code)
print(sorted(r.json().get('diagnostics', {}).keys()))
print(r.json()['diagnostics']['start_command_hint'])
PY
```
Expected:
- status `200`
- diagnostics includes: `configured_endpoint`, `resolved_endpoint`, `endpoint`, `transport`, `last_mcp_tool_failure`
- `start_command_hint` is `node tools/cursor-mcp-server.js`

### B) Verify wrapper/self-check diagnostics for npx/install problems
Run:
```bash
PYTHONPATH=src .venv\\Scripts\\python.exe tools/mcp_browser_self_check.py --timeout-ms 10000 --diagnostics-path outputs/mcp_self_check_diagnostics.json
```
Then inspect:
- `outputs/mcp_self_check_diagnostics.json`
- `wrapper_runtime_diagnostics` and `warnings` fields

Expected:
- If install path is healthy: warnings may be empty.
- If vendor emits `spawn npx ENOENT`: warnings include deterministic codes (`NPM_NPX_NOT_FOUND`, `PLAYWRIGHT_INSTALL_FAILED`) with actionable hints.

## Targeted Test Command Used
```bash
PYTHONPATH=src .venv\\Scripts\\python.exe -m pytest -q \
  tests/integration/test_api.py \
  tests/integration/test_mcp_wrapper_probe.py \
  tests/integration/test_mcp_browser_smoke.py
```
Result: all passing.
