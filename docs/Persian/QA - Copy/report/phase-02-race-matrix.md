# Phase 02 - Section 8: Race Condition Matrix

Generated: 2026-02-20

| Event A | Event B | Simultaneous? | Risk | Mitigation | Status |
|---|---|---|---|---|---|
| approve | timeout | Yes | late-approve could override expired | accept HITL response only when `status=pending` | Closed |
| reject | execution_complete | Low | conflicting terminal semantics | HITL action maps to terminal/cancel path; lifecycle reducer forces terminal consistency | Mitigated |
| ws reconnect | session ended | Yes | stale UI state | reconnect sends `_session_status_message` snapshot | Closed |
| rapid start | previous completion | Yes | UI status drift | lifecycle reducer with terminal guard | Mitigated |
| multiple approval clicks | pending response write | Yes | duplicate response mutation | non-pending guard in `submit_hitl_response` | Closed |
| timeout worker | HITL node timeout | Yes | duplicate terminal emit | node sets `expired` + removes pending; worker processes pending only | Closed |
| session ended event | subsequent failed event | Rare | terminal override ambiguity | reducer only allows completed->failed override with explicit error_code | Accepted with guard |
| ws heartbeat timeout | manual disconnect | Yes | orphan websocket entries | manager disconnect cleanup + probe verification | Closed |
| start_ack missing | terminal status event | Yes | false-complete UI | reducer flags `terminal_without_start_ack` | Mitigated |
| infra preflight failure | graph execution loop | No (should block) | early return without terminal emit | fallback terminal emit in failure paths | Closed |

## Evidence
- `src/aria/core/brain/nodes/hitl.py:161`
- `src/aria/core/brain/nodes/hitl.py:66`
- `src/aria/hitl/timeout_worker.py:24`
- `src/aria/api/websocket/server.py:244`
- `Docs/Persian/QA/report/phase-02-concurrency-probe.json`
- `Docs/Persian/QA/report/phase-02-determinism-probe.json`
