# Phase 01 - Emit Determinism (WS + Internal, Upgraded)

## 1) Objective
اثبات determinism رویدادهای lifecycle با قرارداد canonical جدید:
- exactly-once `session.started`
- exactly-once `session.ended`
- respond-only: `assistant.message` قبل از `session.ended`
- no event after `session.ended`

## 2) Canonical Event Contract

| Event | Source Path | Required Fields | Ordering Rule | Duplicate Guard |
|---|---|---|---|---|
| `session.started` | `src/aria/core/brain/graph.py` | `goal`, `domain`, `status`, `start_ack` | before terminal lifecycle | single run path |
| `assistant.message` | `src/aria/core/brain/graph.py` | `message`, `run_id`, `domain`, `source` | before `session.ended` when assistant response exists | emitted from terminal helper once |
| `session.ended` | `src/aria/core/brain/graph.py` | `run_id`, `status`, `error_code`, `last_response` | terminal event, last lifecycle event | `terminal_emit_count == 1` hard invariant |
| `hitl.pending` | `src/aria/core/brain/nodes/hitl.py` (normalized from `human.action.received`) | `request_id`, `reason`, `context` | before feedback/expire | request_id + pending state |
| `human.feedback.received` | `src/aria/core/brain/nodes/hitl.py` | `request_id`, `response` | after pending | CAS guard |
| `hitl.expired` | `src/aria/core/brain/nodes/hitl.py`, `src/aria/hitl/timeout_worker.py` | `session_id`, `reason`, `error` | timeout terminal branch | atomic expire-if-pending |

WS mapping:
- `src/aria/api/websocket/server.py`: `assistant.message -> ws type assistant.message`

## 3) Fingerprint Harness + Scope

Generator:
- `scripts/qa_phase1_generate_fingerprints.py`

Artifacts:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/respond_only_success.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/execution_error.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_approve.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_reject.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_expire.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/index.json`

Execution log:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_feedback_closure.log`

Scope contract (machine-readable in `index.json`):
- `respond_only_success` and `execution_error`: `canonical_scope = full_lifecycle`
- HITL scenarios: `canonical_scope = hitl_subsequence`
  - meaning: fingerprint canonicalizes HITL sub-sequence only.
  - full lifecycle exactly-once/ordering is validated by:
    - `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
    - `tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py`

## 4) Scenario Results (Post-Upgrade)

From `fingerprints/index.json`:

### 4.1 respond_only_success
- Canonical scope: `full_lifecycle`
- Event order: `session.started -> assistant.message -> session.ended`
- State order: `pending -> completed`
- Fingerprint hash: `1ab4f49139bec494f3d14fb288e3bc38c2b8c5cfdc71ac2b07e921a160958e4b`
- Assertions: PASS

### 4.2 execution_error
- Canonical scope: `full_lifecycle`
- Event order: `session.started -> session.ended`
- State order: `pending -> failed`
- Fingerprint hash: `e20ee89c1a9e4cd66a7f6b16fab0c8f7c74c540fd25c3548de0b59e70163efee`
- Assertions: PASS

### 4.3 hitl_approve
- Canonical scope: `hitl_subsequence`
- Event order: `hitl.pending -> human.feedback.received`
- State order: `waiting_human -> executing`
- Fingerprint hash: `248ec59dc0c36a1788c5127c3bfbbe1b531383c17c7eb797fb0ca7b7fbc2321b`
- Assertions: PASS

### 4.4 hitl_reject
- Canonical scope: `hitl_subsequence`
- Event order: `hitl.pending -> human.feedback.received`
- State order: `waiting_human -> cancelled`
- Fingerprint hash: `c564c4e750fab9a559395c6fc1dbb54a01f4e341336b4172d89b885168fb33af`
- Assertions: PASS

### 4.5 hitl_expire
- Canonical scope: `hitl_subsequence`
- Event order: `hitl.pending -> hitl.expired`
- State order: `waiting_human -> failed`
- Fingerprint hash: `7fb25e72d8014d8751c3e27ba868e282c896106593c78817ca42d14d04657808`
- Assertions: PASS

## 5) Determinism/Integrity Checks

- Exactly-once `session.started`: PASS
- Exactly-once `session.ended`: PASS
- Respond-only `assistant.message` before end: PASS
- No event after terminal end: PASS
- Missing/duplicate detection: PASS

Supporting tests:
- `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
- `tests/unit/core/brain/test_graph_resilience.py`
- `tests/integration/test_websocket.py::test_websocket_maps_assistant_message_event`

## 6) Compatibility and Backward Safety

- `session.ended.last_response` unchanged (backward-compatible).
- `assistant.message` additive only; no remove/rename.
- Kafka mapping for new event remains lifecycle-topic compatible.

## 7) PASS/FAIL (Emit Workstream)

- Event contract completeness: PASS
- Ordering proof (5 scenarios): PASS
- Assistant message canonical rule: PASS
- HITL scope clarity: PASS (machine-readable `canonical_scope`)
- Duplicate suppression: PASS
