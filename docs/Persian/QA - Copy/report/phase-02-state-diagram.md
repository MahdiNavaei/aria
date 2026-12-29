# Phase 02 - Section 7: Formal State Transition Diagram

Generated: 2026-02-20

## Formal Lifecycle Diagram
```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> running: start/submitted
    running --> hitl_pending: planner_low_confidence or safety_hitl
    hitl_pending --> resumed: approve
    hitl_pending --> rejected: reject
    hitl_pending --> expired: timeout
    resumed --> running: execution_continue
    running --> completed: execution_complete
    running --> failed: error
    resumed --> failed: error
    rejected --> failed: terminal_cancel
    expired --> failed: hitl_timeout_terminal
    running --> running: ws_disconnect/reconnect
    completed --> [*]
    failed --> [*]
```

## Transition Mapping Notes
- `hitl_pending` corresponds to persisted `hitl:{session_id}` with `status=pending`.
- `rejected` maps to `TaskStatus.CANCELLED` in HITL action handling, then terminal output path.
- `expired` is explicit in timeout path and timeout worker enforcement.
- `ws_disconnect` does not terminate run state; websocket lifecycle snapshot supports recovery.

## Code Anchors
- Graph guards: `src/aria/core/brain/graph.py:104`, `src/aria/core/brain/graph.py:131`
- HITL transitions: `src/aria/core/brain/nodes/hitl.py:85`
- Timeout transitions: `src/aria/core/brain/nodes/hitl.py:66`, `src/aria/hitl/timeout_worker.py:27`
- WebSocket reconnect snapshot: `src/aria/api/websocket/server.py:318`
