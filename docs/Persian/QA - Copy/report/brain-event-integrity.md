# Brain Event Integrity

## Objective
Guarantee lifecycle/event contract consistency and final-event completeness.

## Integrity Controls
- Event context enforcement remains strict (`session_id` + `trace_id` required) via `EventEmitter`.
- `SESSION_ENDED` emission centralized in Brain finalizer (`graph.py`), eliminating distributed terminal paths.
- Terminal emit uniqueness is runtime-enforced by counter assertion.
- HITL timeout worker now emits only `HITL_EXPIRED`; terminal lifecycle remains Brain-owned.
- WebSocket mapping integrity retained (`event_id`, `event_key`, explicit `hitl.expired` mapping).

## Correlation / Ordering
- Brain run uses `event_context(session_id, trace_id)` for lifecycle events.
- Ordering validated:
  - `SESSION_STARTED` precedes `SESSION_ENDED`.
  - cleanup occurs after terminal emit.

## Validation
- `tests/unit/core/brain/test_graph_resilience.py`
- `tests/unit/adapters/test_kafka_event_bus.py`
- `tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot`
- `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity`
- `tests/integration/test_websocket.py::test_websocket_maps_hitl_expired_event`
- Result: pass.
