# Section 2 - HITL Approve Flow

Generated: 2026-02-20

## Coverage
- Core approve flow: `tests/e2e/test_hitl_e2e.py::test_hitl_flow_returns_execution`
- Double-click approve: `tests/e2e/test_hitl_e2e.py::test_hitl_double_click_approve_is_idempotent`
- Approve near timeout: `tests/unit/test_hitl_node.py::test_hitl_node_approve_at_last_second_before_timeout`
- Approve with WS ack semantics: `tests/integration/test_websocket.py::test_websocket_hitl_response_ack_status`
- Reconnect snapshot: `tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot`

## Evidence
- `Docs/Persian/QA/report/phase-05-e2e/hitl-e2e-suite.txt`
- `Docs/Persian/QA/report/phase-05-e2e/phase5-test-suite-run.txt`

## Results
- HITL pending/approve transition deterministic: PASS
- Resume after approve: PASS
- Double emit/ghost decision: not observed in covered flows

## Verdict
PASS
