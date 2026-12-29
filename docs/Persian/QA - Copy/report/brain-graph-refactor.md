# Brain Graph Refactor

## Objective
Formalize Brain lifecycle to single terminal funnel and prove terminal event uniqueness.

## Changes
- Refactored `src/aria/core/brain/graph.py`:
  - Removed distributed `SESSION_ENDED` emits from normal/timeout/exception branches.
  - Added centralized terminal finalization in `finally`.
  - Added `_terminalize_state(...)` to enforce terminal status (`completed|failed|cancelled`) before emit.
  - Added `_emit_terminal_once(...)` with counter guard.
  - Added runtime invariant assertion:
    - raise if terminal emit count is not exactly 1.
  - Ensured cleanup happens after terminal emit attempt.
- Fixed preflight short-circuit bug:
  - when infra preflight is `ok=false`, set `preflight_failure` and stop graph execution.

## Invariant Enforcement
- Exactly one terminal emit per run.
- No early-return bypass of terminal emit.
- Deterministic failed fallback if final state is non-terminal.

## Validation
- `tests/unit/core/brain/test_graph_resilience.py`:
  - `test_brain_run_returns_failed_state_on_unhandled_exception`
  - `test_state_store_requirement_failure_emits_session_ended`
  - `test_infrastructure_preflight_failure_short_circuits_graph` (new)
  - `test_memory_cleanup_happens_after_session_ended`
  - `test_respond_only_reaches_session_ended`
- Result: pass.
