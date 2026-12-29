# Brain Architecture Map

## Scope
Reviewed Brain-layer files:
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/coordination.py`
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/reasoner.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/nodes/hitl.py`
- `src/aria/core/brain/policy_evaluator.py`
- `src/aria/core/brain/postconditions.py`
- `src/aria/core/brain/nodes/observer.py`
- `src/aria/core/brain/extraction/offers.py`

## Execution Flow Diagram
```mermaid
flowchart TD
  U[User Goal] --> B[Brain.run]
  B --> PF[Infra Preflight]
  PF -->|fail| TERM
  PF -->|ok| START[Emit SESSION_STARTED]

  START --> P[Planner]
  P --> O[Observer]
  O --> R[Reasoner]
  R -->|execute_next| E[Executor]
  R -->|replan| P
  R -->|request_human| H[HITL Node]
  R -->|stop| TERM

  E -->|need HITL| H
  E -->|step done| O
  E -->|plan done| TERM
  E -->|failed/replan| P

  H -->|approve/correct/completed| O
  H -->|reject| TERM
  H -->|timeout| TERM

  TERM[Terminal Candidate] --> POST[Postconditions]
  POST --> FNL[finally{} terminal funnel]
  FNL --> ENDED[Emit SESSION_ENDED once]
  ENDED --> CLEAN[Clear run memory]
  CLEAN --> RET[Return final state]
```

## State Mutation Points
- `planner.py`: sets `plan`, `plan_attempts`, `task_status`, `todo_list`, `memory_context`.
- `observer.py`: sets `current_observation`, `observations_history`, optional `hitl_request`.
- `reasoner.py`: sets `reasoning_trace`, decision updates (`replan`, `request_human`, `stop`).
- `executor.py`: mutates `Step.status/retries/result/error`, `plan.current_step_index`, execution/todo counters.
- `hitl.py`: persists HITL record in Redis and transitions status by response/timeout.
- `graph.py`: enforces terminal state and emits terminal lifecycle event.

## Async Boundaries
- `Brain.run`: `asyncio.wait_for(_consume_graph(), timeout=1800s)`.
- LangGraph runtime: `self.graph.astream(..., stream_mode="values")`.
- External async calls:
  - LLM (planner/reasoner)
  - Eye (observer)
  - Hand/tool execution (executor)
  - Redis HITL polling (`HITLNode._wait_for_response`)
  - Event bus publish (`EventEmitter.emit`)

## Terminal State Paths
- Unified through `finally` in `Brain.run`.
- `_terminalize_state(...)` forces non-terminal outcomes to deterministic `FAILED`.
- `_emit_terminal_once(...)` emits `SESSION_ENDED`.
- Runtime invariant: if terminal emit count is not exactly 1, raise error.
- Cleanup (`clear_run_memory`) executes after terminal emit attempt.

## HITL Pause/Resume Path
- Pause sources: observer (captcha/login), reasoner uncertainty, executor trust/safety.
- Persisted record key: `hitl:{session_id}`.
- Decision state machine (stored in Redis):
  - `waiting -> approved|rejected|expired`
- Resume API (`submit_hitl_response`) accepts only:
  - `status == pending`
  - `decision_state == waiting`
  - supported action (`approve|correct|completed|reject`)
- Timeout path marks `expired`, removes pending index, emits `HITL_EXPIRED`.

## SESSION_ENDED Emit Locations
- Brain terminal funnel only:
  - `src/aria/core/brain/graph.py` (`_emit_terminal_once` called from `finally`)
- Removed distributed terminal emits from:
  - graph normal/timeout/exception branches
  - HITL timeout worker

## Key Stability Notes
- Planner remains structure-first; low-confidence parse now fails safe (`planner_low_confidence`) instead of silently proceeding.
- Reasoner bootstrap anti-loop logic is scoped to current plan attempt (`current_attempt_execution_start`) to avoid global-history false replans.
- Executor call idempotency key is now attempt+params scoped (`trace:step:attempt:capability:params_hash`).
