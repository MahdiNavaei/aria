# Phase 02 Context Understanding

Generated: 2026-02-20
Branch: qa/phase-2-execution-14041201-113007

## Preparation Evidence
- Read inventory: `Docs/Persian/QA/report/phase-02-docs-persian-read-inventory.csv` (recursive read of `Docs/Persian/**`).
- Root report read summary: `Docs/Persian/QA/report/phase-02-root-report-read-summary.txt`.
- Prior QA reports loaded from `Docs/Persian/QA/report/` including all `phase-01-*` artifacts and fix log.

## Graph Architecture
- Brain graph is assembled in `src/aria/core/brain/graph.py` with nodes: `planner`, `observer`, `reasoner`, `executor`, `hitl`.
- Entry point is `planner`; transitions are guarded by `_guarded_should_continue` and `_guarded_after_reasoner` to normalize unknown routes.
- Terminal rule is status-based (`COMPLETED`, `FAILED`, `CANCELLED` => `end`).
- `Brain.run()` emits `SESSION_STARTED`, executes graph (or respond-only path), enforces completion postconditions, emits `SESSION_ENDED`, then clears run memory.

## Brain/Hand Separation
- Brain orchestrates planning/reasoning/state transitions.
- Hand execution happens through executor integrations (`src/aria/core/brain/nodes/executor.py` and hand adapters), while observation comes through Eye.
- Contract separation is maintained by node-level state updates and event emission, not by direct UI control.

## HITL Lifecycle
- HITL request is represented in state (`hitl_request`) and persisted to `hitl:{session_id}` in state store by `src/aria/core/brain/nodes/hitl.py`.
- Node flow: create pending checkpoint -> optional pending index add -> wait for response (poll) -> map response action to task status (`approve/correct/completed` => `EXECUTING`, `reject` => `CANCELLED`) -> clear `hitl_request`.
- Timeout path in HITL node sets `task_status=FAILED` and `error="Human response timeout"`.
- Backend timeout enforcement also exists in `src/aria/hitl/timeout_worker.py`, started in API lifespan (`src/aria/api/main.py`), marking stale pending decisions as `expired` and emitting `HITL_EXPIRED` + `SESSION_ENDED`.

## Resume Logic
- Graph-level resume API exists via `Brain.resume(session_id)` using graph checkpoint stream.
- Task pause/resume endpoints set control flags in state store (`pause:{session_id}`) in `src/aria/api/routes/tasks.py` and websocket control path.
- WebSocket reconnection sends lifecycle snapshot (`_session_status_message`) for continuity.

## WebSocket Contract
- WS server (`src/aria/api/websocket/server.py`) forwards event-bus events to typed WS messages (`status`, `step`, `hitl.pending_created`, `screenshot`, `event`).
- Lifecycle reducer (`_reduce_lifecycle_snapshot`) prevents invalid UI states (e.g., terminal without start ack).
- `SESSION_STARTED/SESSION_ENDED` are mapped to `status` messages with `phase`, `status`, and optional `error_code`, `run_id`, `last_response`.

## Working Memory Lifecycle
- Session working memory persistence is through state store list API (`push_to_memory`, `get_memory`, `clear_memory`) in `src/aria/adapters/redis/state_store.py`.
- `Brain.run()` calls memory cleanup after execution (`MemoryManager.clear_run_memory()`), making cleanup post-terminal.

## Teacher/Judge Integration
- Teacher/Judge modules are present under `src/aria/teacher/*` and `src/aria/core/teacher_judge/*`.
- API surface for teacher review actions is under `src/aria/api/routes/teacher.py`.
- Existing unit coverage includes pipeline/contracts/triggers under `tests/unit/teacher_judge/*`.

## Kafka Event Model
- Event emission uses `EventEmitter`; Kafka transport adapter exists in `src/aria/adapters/kafka/*`.
- Phase-01 fix set producer durability (`enable_idempotence=True`, `acks=all`) to reduce duplicate/loss risk.

## Redis Persistence
- Primary backend is Redis (`StateStore`), with in-memory fallback path when Redis is unavailable.
- HITL pending index is tracked by set `aria:hitl:pending`; session state and memory are key-prefixed with TTL.

## MCP Execution Model
- MCP endpoints and diagnostics exist in `src/aria/api/routes/mcp.py`; health and timeout boundaries are explicit (`connect/tool/nav/screenshot` timeouts from settings).

## Artifact Pipeline
- Artifact persistence/promotion/rollback routes are under `src/aria/api/routes/artifacts.py` with lifecycle status updates in artifact payloads.

## Security Policies
- Event emission includes validation/redaction controls in surrounding layers; constraints and policy flags exist in teacher_judge and UI contract validator.
- No phase-01 changes weakened security checks; compose hardening added `no-new-privileges` and resource bounds.

## Known Historical Bugs and Carry-Forward Risks
- Fixed in Phase-01: stale websocket generic-domain test expectation, kafka producer durability flags, qdrant image compatibility, redisinsight healthcheck.
- Carry-forward risks to verify in Phase-02:
  - potential race between HITL response write and timeout worker expiry.
  - possible dual terminal signaling from `timeout_worker` and normal run completion path.
  - out-of-order WS lifecycle events under reconnect/concurrency.
  - coverage gaps in explicit double-emit prevention tests.

## Phase-02 Verification Scope
- Formal path tracing across `should_continue`/`after_reasoner` and terminal emission.
- HITL pause/resume/timeout correctness under concurrent operations.
- Emit integrity (`session.started`/`session.ended`) and orphan/ghost session detection.
- Deterministic lifecycle ordering and memory cleanup ordering proof.
