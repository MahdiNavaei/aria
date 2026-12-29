# Phase 03 Context Understanding

Generated: 2026-02-20
Branch: qa/phase-3-execution-14041201-120801

## Preparation Evidence
- Recursive docs read: `Docs/Persian/QA/report/phase-03-docs-persian-read-inventory.csv`
- Root report read summary: `Docs/Persian/QA/report/phase-03-root-report-read-summary.txt`
- Previous QA outputs reviewed under `Docs/Persian/QA/report/` including Phase-01 and Phase-02 reports.

## WebSocket Lifecycle Design
- WS lifecycle state is reduced by `_reduce_lifecycle_snapshot()` in `src/aria/api/websocket/server.py`.
- `_run_brain_session()` sends explicit submitted/running/terminal status updates to session clients.
- Event consumer maps `SESSION_STARTED/SESSION_ENDED` to WS `status` events.

## Event Emission Order
- Graph emits `SESSION_STARTED` before execution and `SESSION_ENDED` after final state normalization.
- Failure/timeout fallback paths now emit `SESSION_ENDED` as terminal guarantee.
- HITL timeout now emits explicit `HITL_EXPIRED` and persists timeout state.

## Graph -> WS Emission Coupling
- Graph uses `EventEmitter`; WS event consumer forwards envelope payloads to session/topic subscribers.
- WS reducer protects UI from invalid terminal sequences (`terminal_without_start_ack`, `ended_idle_without_failure`).

## HITL Event Flow
- `HITLNode` emits pending event, persists `hitl:{session_id}`, waits for response.
- Timeout path marks state expired and emits `HITL_EXPIRED`.
- Late responses are ignored unless pending.

## SESSION_ENDED Semantics
- Terminal marker for lifecycle completion/failure.
- Includes `status`, `run_id`, `error_code`, and optional `last_response`.
- Expected to be terminal/no-followup lifecycle event for session run.

## Reconnect Behavior
- On reconnect, server sends `connected` then `_session_status_message()` snapshot with `recovered=true`.
- Reconnect tests exist for mid-run recovery and eventual terminal observation.

## Kafka -> WS Propagation Model
- Event bus backend may be Kafka or in-memory; WS consumer subscribes to domain topics and translates to WS payloads.
- Kafka producer durability hardened in Phase-01 (`acks=all`, idempotence enabled).

## Known Lifecycle Bugs / Incidents (Historical)
- Phase-01: stale generic-domain WS test expectation fixed.
- Phase-02: HITL timeout ghost pending + late response acceptance fixed.
- Phase-02: early failure paths in graph now emit terminal `SESSION_ENDED`.

## Silent Failure Risk Areas to Audit in Phase-03
- Assistant message emission consistency relative to session lifecycle events.
- Event order under reconnect/backpressure.
- Duplicate lifecycle events during retries/restarts.
- WS replay correctness under network churn.
