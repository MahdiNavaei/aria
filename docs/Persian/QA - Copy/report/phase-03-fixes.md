# Phase 03 - Section 8: Mandatory Fixes

Generated: 2026-02-20

## Fix WS-001: Propagate Event Identity to WS Contract
- Root cause: WS event messages lacked explicit identity fields for downstream dedupe/idempotency.
- Patch: added `event_id` and `event_key` to mapped WS messages.
- Code: `src/aria/api/websocket/server.py` (`_map_event_to_ws_message`).
- Validation:
  - `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity`

## Fix WS-002: Explicit HITL Expiry Message Mapping
- Root cause: `HITL_EXPIRED` events were forwarded as generic events; no dedicated WS message type for expiry UX/logic.
- Patch: map `EventType.HITL_EXPIRED` to `type='hitl.expired'` with timeout context payload.
- Code: `src/aria/api/websocket/server.py`.
- Validation:
  - `tests/integration/test_websocket.py::test_websocket_maps_hitl_expired_event`

## Fix WS-003: Strengthened Lifecycle Ordering Assertions
- Root cause: lifecycle-order guarantees were partially implicit in tests.
- Patch:
  - Assert `session.started` precedes `session.ended` in respond-only flow.
  - Assert `hitl.expired` precedes `session.ended` in timeout worker flow.
  - Assert one-shot `session.ended` in failure-preflight path.
- Code:
  - `tests/unit/core/brain/test_graph_resilience.py`
  - `tests/unit/hitl/test_timeout_worker.py`

## Before/After Validation
- Baseline: `Docs/Persian/QA/report/phase-03-test-run-baseline.txt` (26 passed, prior contract checks absent)
- After fixes: `Docs/Persian/QA/report/phase-03-test-run-fix-1.txt` (28 passed)
- Regression: `Docs/Persian/QA/report/phase-03-regression-phase01-02.txt` (68 passed)

## Architectural Compliance
- No rename of existing WS event types.
- No payload schema removal.
- No test disabling.
- Minimal targeted changes only.
