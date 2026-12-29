# Brain Reasoning Stability

## Objective
Stabilize Planner/Reasoner behavior under noisy observation and malformed planning output.

## Planner Hardening
- `src/aria/core/brain/nodes/planner.py`
  - Unknown capability normalization fallback now marks parse as low-confidence.
  - In automation mode, low-confidence planning fails deterministically (`planner_low_confidence`) instead of silent continuation.
  - Planner success paths clear stale `error/error_code/error_details`.

## Reasoner Hardening
- `src/aria/core/brain/nodes/reasoner.py`
  - Bootstrap anti-loop guard now uses per-attempt execution count (`current_attempt_execution_start`) not whole-run history.
  - Prevents false replan storms at the beginning of new attempts.
  - Keeps deterministic `execute_next` override when observation is degraded and no actual attempt progress exists.

## Observer Interaction Stability
- `src/aria/core/brain/nodes/observer.py`
  - Clears stale run-level error on successful/fast-fallback observation.
  - Fast fallback trigger narrowed to true timeout-derived states.

## Validation
- `tests/unit/test_planner.py`
- `tests/unit/test_reasoner.py`
- `tests/unit/test_observer.py`
- `tests/unit/core/brain/test_coordination_guardrails.py`
- `tests/unit/core/brain/test_graph_resilience.py::test_respond_only_reaches_session_ended`
- Result: pass.
