# Phase 03 - Section 2: Lifecycle Event Order Verification

Generated: 2026-02-20

## Scenarios Verified
1. Respond-only
2. HITL approve
3. HITL reject
4. HITL expire
5. Execution error

## Timeline Evidence
- Respond-only: `session.started -> session.ended` with `last_response` present.
  - Test: `tests/unit/core/brain/test_graph_resilience.py::test_respond_only_reaches_session_ended`
- HITL approve/reject:
  - `human.action.received -> human.feedback.received -> status transition`
  - Test: `tests/unit/test_hitl_node.py`
- HITL expire:
  - `hitl.expired -> session.ended`
  - Test: `tests/unit/hitl/test_timeout_worker.py::test_enforce_expired_hitl_marks_status_and_emits_events`
- Execution error:
  - `session.started -> session.ended(failed)`
  - Test: `tests/unit/core/brain/test_graph_resilience.py::test_brain_run_returns_failed_state_on_unhandled_exception`

## Ordering Verification Results
- `session.started` first in verified full-run scenarios: **Pass**
- `assistant message context` before completion (`last_response`): **Pass** for respond-only scenario
- `hitl.pending` before HITL resolution: **Pass**
- `hitl.expired` before timeout termination: **Pass**
- `session.ended` terminal lifecycle event: **Pass**
- event after terminal lifecycle in verified scopes: **Not observed**

## Coverage Percentage
- Required scenarios: 5
- Verified scenarios: 5
- Coverage: **100%**

## Supporting Artifacts
- `Docs/Persian/QA/report/phase-03-test-run-fix-1.txt`
- `Docs/Persian/QA/report/phase-03-code-evidence.txt`
