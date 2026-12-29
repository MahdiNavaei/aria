# Brain HITL Hardening

## Objective
Make HITL transitions deterministic, backend-enforced, and re-entrant safe.

## Changes
- `src/aria/core/brain/nodes/hitl.py`:
  - Added explicit decision-state enum:
    - `waiting`, `approved`, `rejected`, `expired`
  - Persisted `decision_state` with HITL record.
  - Timeout path now writes:
    - `status=expired`
    - `decision_state=expired`
    - `expired_at`
    - pending-index removal
  - `submit_hitl_response(...)` now accepts only:
    - `status == pending`
    - `decision_state == waiting`
    - action in `approve|correct|completed|reject`
  - Double-submit is idempotent (`False` on second click).
- `src/aria/hitl/timeout_worker.py`:
  - Marks `decision_state=expired`.
  - Emits only `HITL_EXPIRED` (removed distributed `SESSION_ENDED` emit).

## Transition Model
- `waiting -> approved` (approve/correct/completed)
- `waiting -> rejected` (reject)
- `waiting -> expired` (timeout worker or node timeout)
- No transition allowed from terminal decision states.

## Validation
- `tests/unit/test_hitl_node.py`
- `tests/unit/hitl/test_timeout_worker.py`
- `tests/e2e/test_hitl_e2e.py` with `ARIA_RUN_E2E=1`
  - approve flow
  - reject flow
  - timeout flow
  - double-click idempotency
  - 5-session concurrency isolation
- Result: pass.
