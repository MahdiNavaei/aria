# Brain State Safety Analysis

## Audited Files
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/coordination.py`
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/nodes/hitl.py`

## Findings

### Mutable Shared State
- `AgentState` is mutable and contains nested mutable objects (`Plan`, `Step`, lists).
- `record_execution(...)` mutates state inline.
- Executor mutates step/plan objects inline.

Assessment:
- Deterministic under current single-session sequential LangGraph execution model.
- Not a fully transactional state machine.

### Atomicity and Concurrency
- No explicit CAS/version field in `AgentState`.
- No per-session lock layer in Brain; safety relies on one active flow per session/thread id.
- HITL Redis updates are guarded logically (`pending + waiting`) but not transactional CAS.

### Cross-Run Leakage Risk
- Process-wide singletons exist (brain handle/checkpointer), but session isolation is keyed by `thread_id/session_id`.
- Idempotency strengthening in execution schema reduces duplicate external action risk across retries.

## Hardening Applied
- Terminal state enforcement is centralized and deterministic (`graph.py`).
- Terminal emit exactly-once runtime assert added.
- HITL decision-state enum and transition guards added.
- Execution idempotency key includes attempt + parameter fingerprint.
- Planner and observer stale-error carryover paths cleaned to reduce cross-attempt contamination.

## Remaining Gaps
- No formal transactional state store with compare-and-swap versioning for all graph updates.
- External side-effects can still occur before a durable, globally replayable checkpoint.

## Decision
- Kept minimal root-cause patches (no architectural rewrite).
- Current posture is acceptable for QA continuation with explicit residual-risk tracking.
