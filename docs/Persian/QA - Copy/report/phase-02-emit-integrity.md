# Phase 02 - Section 4: Double Emit & Ghost Session Detection

Generated: 2026-02-20

## Checks Executed
- Baseline lifecycle suites and websocket lifecycle tests.
- Targeted timeout/late-response tests for duplicate terminal prevention.
- WebSocket reconnect/status snapshot tests.
- WS cleanup probe for ghost connection entries.

## Results
- Duplicate `session.started`: **Not observed** in tested flows.
- Duplicate `session.ended`: **Risk mitigated** by:
  - `HITLNode` timeout marking state as `expired` and removing pending index.
  - timeout worker processing only `status == pending`.
  - `submit_hitl_response` ignoring non-pending responses.
- Orphan WS events: **Not observed** in test matrix.
- Ghost sessions in Redis/WS lifecycle map: **Not observed** in probes.
- Terminal state without event handling: **Addressed** by `SESSION_ENDED` fallback emissions in `Brain.run` failure/timeout paths.

## Evidence
- Graph fallback terminal emit paths: `src/aria/core/brain/graph.py:536`, `src/aria/core/brain/graph.py:563`
- HITL duplicate-prevention guards: `src/aria/core/brain/nodes/hitl.py:66`, `src/aria/core/brain/nodes/hitl.py:161`
- Timeout worker pending-only enforcement: `src/aria/hitl/timeout_worker.py:24`
- WS lifecycle reducer controls out-of-order/terminal transitions: `src/aria/api/websocket/server.py:244`
- Deterministic lifecycle and reconnect tests: `tests/integration/test_websocket.py`
- Probe artifacts:
  - `Docs/Persian/QA/report/phase-02-ws-leak-probe.json`
  - `Docs/Persian/QA/report/phase-02-determinism-probe.json`

## Conclusion
No active double-emit or ghost-session defect remained in verified Phase-02 scope after fixes.
