# Phase 02 - Section 3: Timeout Enforcement Audit

Generated: 2026-02-20

## Backend-Level Enforcement Check
- Timeout enforcement exists in backend runtime, not UI-only:
  - `HITLNode` poll timeout path in `src/aria/core/brain/nodes/hitl.py`.
  - background worker loop in `src/aria/hitl/timeout_worker.py` started by API lifespan (`src/aria/api/main.py`).

## Verified Requirements
- Backend timeout exists: **Yes**
- Expired decisions transition state: **Yes** (`pending -> expired`)
- Expiry emits correct event: **Yes** (`HITL_EXPIRED`, plus terminal `SESSION_ENDED` in worker path)
- Expiry prevents further execution: **Yes** (non-pending responses ignored in `submit_hitl_response`)
- No silent expiration: **Yes** (explicit expiry event emission in both node-timeout and worker-timeout paths)

## Findings and Fixes
1. Direct HITL timeout previously did not mark persisted state as expired.
2. Direct HITL timeout previously did not emit explicit expiry signal.
3. Late response after expiry was accepted.

All three fixed in `src/aria/core/brain/nodes/hitl.py`.

## Evidence
- `src/aria/core/brain/nodes/hitl.py:66`
- `src/aria/core/brain/nodes/hitl.py:80`
- `src/aria/core/brain/nodes/hitl.py:161`
- `src/aria/hitl/timeout_worker.py:19`
- `src/aria/hitl/timeout_worker.py:44`
- `tests/unit/test_hitl_node.py:75`
- `tests/unit/test_hitl_node.py:138`
- `tests/unit/hitl/test_timeout_worker.py:85`
