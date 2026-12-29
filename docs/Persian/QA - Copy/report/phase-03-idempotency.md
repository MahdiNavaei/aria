# Phase 03 - Section 3: Idempotency & Duplicate Emit Detection

Generated: 2026-02-20

## What Was Verified
- No duplicate `session.started`/`session.ended` in verified regression flows.
- Timeout duplicate-terminal race reduced by pending-state guards.
- WS messages now expose `event_id` + `event_key` for consumer-level dedupe.
- Kafka producer idempotence remains enabled from Phase-01 hardening.

## Fixes Applied in Phase-03
1. Added event identity propagation to WS message contract:
- `event_id`
- `event_key`

2. Added explicit mapping for `hitl.expired` event to dedicated WS type.

## Duplicate Detection Findings
| Area | Finding | Status |
|---|---|---|
| Graph terminal emit | fallback guard prevents missing terminal; tests show one-shot terminal in failure path | Pass |
| HITL timeout vs worker | non-pending guard prevents late mutation and duplicate handling | Pass |
| WS status lifecycle | reducer stabilizes out-of-order terminal inputs | Pass |

## Evidence
- Code: `src/aria/api/websocket/server.py:347`, `src/aria/api/websocket/server.py:431`
- Tests:
  - `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity`
  - `tests/integration/test_websocket.py::test_websocket_maps_hitl_expired_event`
  - `tests/unit/core/brain/test_graph_resilience.py::test_state_store_requirement_failure_emits_session_ended`
  - `tests/unit/hitl/test_timeout_worker.py::test_enforce_expired_hitl_skips_non_pending_state`

## Residual Risk
- Server-side WS dedupe cache is not yet explicit; dedupe is currently consumer-driven via identity fields + lifecycle reducer.
