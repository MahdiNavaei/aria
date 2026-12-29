# Phase 02 - WebSocket Integrity and Replay

## 1) Evidence Inputs

WS artifacts:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/reconnect/ws_event_contract_map.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/event-traces/respond_only_success.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/event-traces/execution_error.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/event-traces/hitl_approve.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/event-traces/hitl_reject.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/event-traces/hitl_expire.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/reconnect/*_replay_diff.md`

WS test logs:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_redis_ws.log`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_unit.log`
- Phase-01 terminal exactly-once carry-over proof:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_targeted_suite.log`

## 2) WS Contract Audit

Mapping code:
- `src/aria/api/websocket/server.py:409`
- Lifecycle reducer: `src/aria/api/websocket/server.py:301`

| Event Type | WS Type | Required Output Characteristics |
|---|---|---|
| `session.started` | `status` | includes `status`, `phase`, `start_ack=true` |
| `assistant.message` | `assistant.message` | includes `message`, `run_id`, `domain` |
| `session.ended` | `status` | includes terminal `status`, `phase`, `last_response` |
| `human.action.received` | `hitl.pending_created` | includes `request_id`, `reason`, `timeout`, `context` |
| `human.feedback.received` | `event` | includes `request_id`, `response` |
| `hitl.expired` | `hitl.expired` | includes `session_id`, `reason`, `error` |

## 3) Scenario Trace Timelines

| Scenario | Source Event Sequence | WS Sequence | Evidence |
|---|---|---|---|
| respond-only | `session.started -> assistant.message -> session.ended` | `status -> assistant.message -> status` | `ws/event-traces/respond_only_success.json` |
| execution error | `session.started -> session.ended` | `status -> status` | `ws/event-traces/execution_error.json` |
| HITL approve | `hitl.pending -> human.feedback.received` | `hitl.pending_created -> event` | `ws/event-traces/hitl_approve.json` |
| HITL reject | `hitl.pending -> human.feedback.received` | `hitl.pending_created -> event` | `ws/event-traces/hitl_reject.json` |
| HITL expire | `hitl.pending -> hitl.expired` | `hitl.pending_created -> hitl.expired` | `ws/event-traces/hitl_expire.json` |

Replay diff files for all 5 scenarios report:
- `replay_result: PASS`
- exact source-vs-mapped event counts preserved.

## 4) Reconnect and Loss/Backpressure Safety

Deterministic reconnect and lifecycle assertions are covered in `tests/integration/test_websocket.py`:
- `test_websocket_reconnect_receives_status_snapshot`
- `test_websocket_start_ack_followed_by_progress_and_terminal`
- `test_websocket_lifecycle_transitions_are_deterministic`
- `test_websocket_lifecycle_out_of_order_terminal_fails`
- `test_websocket_maps_assistant_message_event`
- `test_websocket_maps_hitl_expired_event`

All included in log:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_suite_integration_redis_ws.log` (`26 passed`)

## 5) WebSocket Invariants (W1..W4)

| Invariant | Result | Evidence |
|---|---|---|
| W1 No silent drop of critical lifecycle events | PASS | Event traces contain expected lifecycle/HITL events per scenario; `phase02_suite_integration_redis_ws.log` |
| W2 Replay integrity (reconnect delivers consistent state/order) | PASS | `ws/reconnect/*_replay_diff.md` all PASS; reconnect snapshot test in `test_websocket_reconnect_receives_status_snapshot` |
| W3 No duplicate emit (especially terminal) | PASS | Runtime terminal emit guard in `src/aria/core/brain/graph.py:509`; Phase-01 adversarial C1/C2 terminal proofs in `phase01_targeted_suite.log` |
| W4 No missing terminal emits | PASS | Respond-only and error traces include terminal status; `test_websocket_start_ack_followed_by_progress_and_terminal` enforces terminal visibility |

## 6) Recommendations (Non-Blocking)

1. Add WS replay idempotency-key assertions directly into phase-02 trace artifacts (currently validated by event identity fields and lifecycle guards).
2. Add a dedicated Phase-02 WS chaos trace for mid-emit disconnect to artifact set (integration tests already cover reconnect/heartbeat logic).

## 7) Verdict

WebSocket integrity result: **PASS**.
All mandatory WS invariants `W1..W4` are evidenced by trace artifacts plus deterministic integration tests.
