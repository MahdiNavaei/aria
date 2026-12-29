# Brain Invariant Audit

## Evidence Base
- Static audit over Brain code paths.
- Runtime evidence from:
  - `tests/unit/core/brain/test_graph_resilience.py`
  - `tests/unit/core/brain/test_observe_before_act.py`
  - `tests/unit/test_hitl_node.py`
  - `tests/unit/hitl/test_timeout_worker.py`
  - `tests/unit/test_executor.py`
  - `tests/unit/test_reasoner.py`

## Invariant Results
| # | Invariant | Status | Evidence |
|---|---|---|---|
| 1 | Every run passes through exactly ONE terminal handler | PASS | `Brain.run` terminal funnel in `finally` with centralized `_terminalize_state` |
| 2 | `SESSION_ENDED` emitted exactly once | PASS | `terminal_emit_count` guard + runtime assert (`!=1` raises) |
| 3 | State cleanup happens AFTER final emit | PASS | `finally`: `_emit_terminal_once` before `_cleanup_run_memory` |
| 4 | No early return bypasses terminal emit | PASS | all paths (success/timeout/exception) converge to `finally` |
| 5 | No exception swallow prevents terminal resolution | PASS | terminal resolution in `finally`; emit failure escalates via `terminal_emit_failed` |
| 6 | HITL pause/resume is re-entrant safe | PASS | `submit_hitl_response` guards pending+waiting and action validation |
| 7 | Executor side-effects are idempotent or checkpointed | WARN | idempotency key hardened; durable pre-side-effect checkpoint still limited |
| 8 | No ghost sessions possible | WARN | strongly reduced by terminal funnel/idempotency; crash-before-commit risk remains for external side-effects |
| 9 | No orphan run possible | PASS | timeout + exception paths produce deterministic failed terminal outcome |
| 10 | Graph cannot complete without deterministic terminal state | PASS | `_terminalize_state` enforces terminal status before emit |

## Key Fixes That Closed Failing Invariants
- Centralized terminal emit in `finally` (`graph.py`).
- Runtime uniqueness assert for terminal emits.
- Forced terminal fallback for non-terminal final state.
- HITL explicit decision-state machine and double-response guard.
- Infra preflight short-circuit bug fixed (`preflight_failure` assignment when infra `ok=false`).

## Residual Risk
- Full crash-replay safety for non-idempotent external side-effects still depends on downstream capability implementations and durable checkpoints.
