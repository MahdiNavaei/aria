# Phase 04 - Section 10: Mandatory Fixes

Generated: 2026-02-20

## Fix HITL-003: API idempotency signal for HITL response
- Root cause: response submit path had no explicit accepted/ignored signal.
- Patch:
  - `src/aria/core/brain/nodes/hitl.py`: `submit_hitl_response()` now returns `bool`.
  - `src/aria/api/websocket/server.py`: ack includes `status=accepted|ignored`.
  - `src/aria/api/routes/tasks.py`: returns accepted/ignored and avoids state mutation on ignored.
- Validation:
  - `tests/unit/test_hitl_node.py`
  - `tests/integration/test_websocket.py::test_websocket_hitl_response_ack_status`
  - `tests/integration/test_tasks_hitl_route.py`

## Fix HITL-004: Resume/reject correctness test hardening
- Root cause: approve flow test was permissive and did not assert execution resume.
- Patch:
  - strengthened `tests/unit/test_hitl_node.py` for:
    - approve -> executing
    - reject -> cancelled
    - last-second approve before timeout
    - double-click idempotency
- Validation: included in `phase-04-test-run-fix-3.txt`.

## Fix UX-001: HITL clarity fields
- Root cause: UX lacked explicit decision context and timeout/risk captions.
- Patch:
  - `src/aria/ui/components/hitl_panel.py`
- Validation:
  - `tests/unit/ui/test_hitl_panel.py`

## Fix SAFETY-001: Unsafe auto-approve for high-risk actions
- Root cause: `RiskLevel.HIGH` could become `CONFIRM` under auto-approve preference.
- Patch:
  - `src/aria/core/safety/risk_detector.py`: HIGH always `REQUIRE_HUMAN`.
- Validation:
  - `tests/unit/test_risk_detector.py`
  - `tests/integration/test_safety_integration.py`

## Fix KAFKA-001: Missing explicit topic mapping for HITL expiry
- Root cause: `HITL_EXPIRED` defaulted to fallback topic.
- Patch:
  - `src/aria/adapters/kafka/event_bus.py`
  - `tests/unit/adapters/test_kafka_event_bus.py`
- Validation: topic mapping + idempotency tests pass.

## Before/After Validation
- Earlier run: `Docs/Persian/QA/report/phase-04-test-run-fix-1.txt` (57 passed)
- Final run: `Docs/Persian/QA/report/phase-04-test-run-fix-3.txt` (62 passed)
- Regression: `Docs/Persian/QA/report/phase-04-regression-phase01-03-fix-3.txt` (99 passed)
- Safety suite: `Docs/Persian/QA/report/phase-04-safety-suite-fix-3.txt` (26 passed, 1 skipped)

## Performance Guardrail Check
- `Docs/Persian/QA/report/phase-04-performance-check.txt`
- 62 tests passed in 14.13s; no new timeout loops or terminal deadlocks observed.
