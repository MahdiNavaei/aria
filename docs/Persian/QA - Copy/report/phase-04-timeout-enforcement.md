# Phase 04 - Section 1: Backend Timeout Enforcement Verification

Generated: 2026-02-20

## Scope
Validated that HITL timeout is enforced in backend state and event flow, not only in UI.

## Reproducible Checks
1. Run `tests/unit/test_hitl_node.py::test_hitl_node_timeout`
- Verifies pending HITL becomes `expired`.
- Verifies pending index removal.
- Verifies `hitl.expired` emission.

2. Run `tests/unit/hitl/test_timeout_worker.py::test_enforce_expired_hitl_marks_status_and_emits_events`
- Simulates backend timeout worker expiry path.
- Verifies ordered emission: `hitl.expired` before `session.ended`.
- Verifies terminal payload has `error_code=hitl_timeout`.

3. Run `tests/unit/hitl/test_timeout_worker.py::test_enforce_expired_hitl_skips_non_pending_state`
- Verifies no duplicate terminal event from already-terminal state.

## Evidence
- `Docs/Persian/QA/report/phase-04-test-run-fix-3.txt` (62 passed)
- `Docs/Persian/QA/report/phase-04-regression-phase01-03-fix-3.txt` (99 passed)

## Result
- Backend timeout enforcement: PASS
- Expired decisions auto-transition state: PASS
- Expiry emits WS/Kafka-consumable event: PASS (`hitl.expired`)
- Timeout path leads to terminal state (`session.ended`) through timeout worker and graph terminal emission: PASS
- No orphan pending record in enforced expiry flow: PASS
