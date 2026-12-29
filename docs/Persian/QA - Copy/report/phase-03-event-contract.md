# Phase 03 - Section 1: Event Contract Enumeration

Generated: 2026-02-20

## Canonical Event Types (Runtime)
- Source enum: `src/aria/models/events/envelope.py`
- WS mapping: `src/aria/api/websocket/server.py` (`_map_event_to_ws_message`)

| Canonical Event | WS Message Type | Required Payload Fields | Optional Payload Fields | Emission Trigger (file:line) | Ordering Constraint | Terminal? |
|---|---|---|---|---|---|---|
| `session.started` | `status` | `data.status`, `data.phase`, `data.start_ack` | `data.run_id`, `data.last_response`, `data.error_code` | `src/aria/core/brain/graph.py:386`, mapped at `src/aria/api/websocket/server.py:380` | must precede terminal | No |
| `assistant.message` | (carried as `status.data.last_response`) | `data.last_response` (when available) | `data.run_id` | produced from final state at `src/aria/core/brain/graph.py:482`, delivered via status mapping | must occur before/with terminal completion context | No |
| `hitl.pending` | `hitl.pending_created` | `request_id`, `reason`, `timeout`, `task_id` | `context`, `options`, risk/UX fields | `src/aria/core/brain/nodes/hitl.py:37`, mapped at `src/aria/api/websocket/server.py:410` | before HITL pause resolution | No |
| `hitl.expired` | `hitl.expired` | `reason` | `error`, `session_id` | `src/aria/core/brain/nodes/hitl.py:80`, `src/aria/hitl/timeout_worker.py:36`, mapped at `src/aria/api/websocket/server.py:431` | before terminal timeout fail | No |
| `session.ended` | `status` | `data.status`, `data.phase` | `data.error_code`, `data.run_id`, `data.last_response` | `src/aria/core/brain/graph.py:476` (+ fallback `:540`, `:567`), mapped at `src/aria/api/websocket/server.py:438` | must be terminal lifecycle status | Yes |

## Envelope Identity Fields
All mapped WS event messages now carry:
- `event_id`
- `event_key` (falls back to `event_id` when absent)

Evidence: `src/aria/api/websocket/server.py:347`.

## Classification Notes
- Lifecycle terminality is controlled by reducer state (`terminal` flag), not only raw event type.
- `assistant.message` is represented by `last_response` in lifecycle status payload in current contract.
