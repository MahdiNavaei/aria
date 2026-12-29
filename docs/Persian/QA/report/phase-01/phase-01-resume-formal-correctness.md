# Phase 01 - Resume Formal Correctness (HITL, Re-validated)

## 1) Objective
اثبات اینکه Upgradeهای A/B/C هیچ رگرسیونی در مسیر HITL ایجاد نکرده‌اند:
- checkpoint integrity
- approve path correctness
- reject irreversibility
- race safety

## 2) Checkpoint Structure (Persisted State)

Source: `src/aria/core/brain/nodes/hitl.py`

Fields persisted for pending HITL request (`hitl:{session_id}`):
- `request`
- `status = pending`
- `decision_state = waiting`
- `created_at`
- `expires_at`
- `trace_id`
- `step_id`
- `call_id`

Pending index:
- `hitl_pending_add(session_id, expires_at)`

Evidence artifacts:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_approve.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_reject.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/hitl_expire.json`

## 3) Approve / Reject / Expire Correctness

### 3.1 Approve
- Expected:
  - apply once
  - state -> `responded`, `decision_state=approved`
  - task status -> `executing`
- Evidence:
  - `tests/unit/test_hitl_node.py::test_hitl_node_approve_resumes_execution`
  - `tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py`

### 3.2 Reject
- Expected:
  - state -> `responded`, `decision_state=rejected`
  - task status -> `cancelled`
  - cannot resume later
- Evidence:
  - `tests/unit/test_hitl_node.py::test_hitl_node_reject_transitions_to_cancelled`
  - `tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py::test_phase01_reject_is_irreversible_after_first_apply`

### 3.3 Expire
- Expected:
  - timeout -> `status=expired`, `decision_state=expired`
  - `hitl.expired` emitted
  - task status -> `failed`
- Evidence:
  - `tests/unit/test_hitl_node.py::test_hitl_node_timeout`
  - `tests/integration/test_hitl_timeout_multi_worker.py`

## 4) Race Matrix (Minimum Set)

| Scenario | Evidence | Result |
|---|---|---|
| approve vs timeout | `tests/integration/test_hitl_timeout_cas_with_response_race.py` + `tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py` | PASS |
| approve vs restart/lease turnover | `tests/integration/test_lock_crash_restart_semantics.py` | PASS |
| reject vs WS reconnect | `tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot` + reject irreversibility test | PASS |
| double-click approve | `tests/unit/test_hitl_node.py::test_submit_hitl_response_idempotent_on_double_click` | PASS |

Race log:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_hitl_race_matrix.log`

## 5) Regression Statement for Upgrade A/B/C

Upgrades applied:
- A: dependency-level boot probe expansion
- B: additive `assistant.message` lifecycle event
- C: adversarial duplicate terminal emit tests

Impact on HITL resume flow:
- No behavior regression observed.
- HITL path assertions remained green in upgraded targeted suite.

## 6) PASS/FAIL

- Pause checkpoint integrity: PASS
- Approve correctness: PASS
- Reject irreversibility: PASS
- Timeout correctness: PASS
- Concurrency/race behavior: PASS

