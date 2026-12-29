# Code-Only Repair Summary (ARIA)

## Branch
- `fix/codeonly_bug_sprint_20260218_0313`

## Fixed Items

### BUG A - False completion when expected artifacts are missing
- Commit: `0fd76a3`
- What changed:
  - Added artifact post-condition module: `src/aria/core/brain/postconditions.py`.
  - Added expected artifact inference from goal and completion verification before final success in `src/aria/core/brain/graph.py`.
  - Added structured failure metadata in state (`error_code`, `error_details`, `expected_artifacts`) in `src/aria/core/brain/state.py`.
  - Completion is downgraded to `FAILED` with `error_code=missing_output_artifact` when expected outputs are missing/invalid.
- Tests added:
  - `tests/unit/core/brain/test_postconditions.py`
    - missing artifact -> fail with `missing_output_artifact`
    - present artifact -> pass
    - integration-ish Brain run completion-without-file -> final `FAILED`
    - regression: non-artifact goals still complete

### BUG B - Lifecycle transition instability / idle terminal confusion
- Commit: `380075e`
- What changed:
  - Added deterministic lifecycle reducer in `src/aria/api/websocket/server.py`.
  - `SESSION_ENDED` now uses payload status mapping (no forced `completed`).
  - Added explicit start-ack semantics (`start_ack`) and lifecycle phase tracking.
  - Updated cancellation mapping to `cancelled` (not silent `idle` terminal success).
  - Added start-ack payload in `src/aria/core/brain/graph.py` `SESSION_STARTED` event.
- Tests added:
  - `tests/integration/test_websocket.py`
    - submit -> start_ack -> running -> completed
    - out-of-order terminal event handling
    - `idle` terminal is converted to failure semantics

### BUG C - Ollama hardening (JSON/503/protocol mismatch)
- Commit: `2680488`
- What changed:
  - Added typed errors: `OllamaConfigError`, `OllamaResponseError`, `OllamaTransientError`.
  - Added base URL validation for scheme/port mismatch fail-fast.
  - Added bounded retries (max 2) for transient failures.
  - Added robust non-JSON/empty-body handling with typed transient errors.
  - Guarded HTTP fallback with endpoint/scheme/host consistency check.
  - Circuit breaker is now endpoint-scoped (`ollama:<scheme>://<host>:<port>`).
  - Logging now uses status code and response length for HTTP faults.
- Tests added/updated:
  - `tests/unit/test_ollama_client_fallback.py`
    - role fallback regression
    - extended options regression
    - scheme mismatch fail-fast
    - empty-body retry and graceful fail
    - 503 retry and graceful fail
    - endpoint-scoped breaker name
  - `tests/unit/core/resilience/test_circuit_breaker.py`
    - half-open recovery and cooldown reset behavior

### BUG D - Prompt-injection/safety-loop timeout determinism
- Commit: `d06bf8c`
- What changed:
  - Added explicit safety bounds for adaptive browser fallback loop in `src/aria/adapters/browser/adapter.py`:
    - max tool steps
    - max wall-clock runtime
  - On limit breach, returns safe terminal failure with `error_code=safety_timeout`.
  - Added pre-action timeout guard to prevent additional tool invocation after timeout trigger.
- Tests added:
  - `tests/unit/adapters/test_browser_adapter.py`
    - timeout returns `safety_timeout`
    - no tool execution after timeout trigger
    - max-step exhaustion triggers `safety_timeout`

## Regression Verification (code-only)
- Verified prior commit area `5e87518` (graph/checkpointer path) via:
  - `tests/unit/core/brain/test_graph_resilience.py`
- Verified prior commit area `73ff5b8` (ollama fallback path) via:
  - existing + new `tests/unit/test_ollama_client_fallback.py`

## Commands Run

### Targeted tests (pass)
- `python -m pytest -q tests/unit/core/brain/test_postconditions.py`
- `python -m pytest -q tests/integration/test_websocket.py -k "lifecycle or run_brain_session_always_stops_screenshot_stream"`
- `python -m pytest -q tests/unit/test_ollama_client_fallback.py tests/unit/core/resilience/test_circuit_breaker.py`
- `python -m pytest -q tests/unit/adapters/test_browser_adapter.py -k "safety_timeout or llm_react_timeout"`
- `python -m pytest -q tests/unit/core/brain/test_postconditions.py tests/unit/core/brain/test_graph_resilience.py tests/unit/test_ollama_client_fallback.py tests/unit/core/resilience/test_circuit_breaker.py tests/integration/test_websocket.py tests/unit/adapters/test_browser_adapter.py -k "not navigate_accepts_timeout_and_wait_until and not navigate_invalid_wait_until_falls_back_to_domcontentloaded"`

### Result
- `48 passed, 2 deselected` in the final bundled run above.

## Static Checks
- `ruff check` on touched modules currently reports existing strict-style violations (legacy + project-wide strict rules), not limited to these fixes.
- `mypy` full run timed out in this environment.
- `mypy --follow-imports=skip` for selected files reports existing typing strictness issues in `src/aria/core/llm/ollama.py` due dynamic/Any-heavy interfaces.

## Remaining Known Issues
- Full `tests/unit/adapters/test_browser_adapter.py` run has two pre-existing failures unrelated to this repair set:
  - `test_navigate_accepts_timeout_and_wait_until`
  - `test_navigate_invalid_wait_until_falls_back_to_domcontentloaded`
  - Both call `_navigate()` without required `context` argument.
- Vendor/untracked paths remain untouched by design (`vendor/*`).

## Why this should unblock next E2E
- Runs that claim artifact outputs now fail correctly when files are missing/invalid.
- Lifecycle signaling is deterministic with start-ack and robust terminal handling.
- Ollama transient/protocol failure modes are bounded and typed (no unhandled JSON decode crash path).
- Safety evaluation loops now terminate predictably (`safety_timeout`) and stop tool execution after timeout.
