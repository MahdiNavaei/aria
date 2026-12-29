# Phase 04 - Section 4: Reject Termination Correctness

Generated: 2026-02-20

## Simulated Scenarios
1. Reject immediately
- Test: `tests/unit/test_hitl_node.py::test_hitl_node_reject_transitions_to_cancelled`
- Result: `task_status=cancelled`, request cleared, explicit rejection reason kept.

2. Reject near timeout threshold
- Route/API idempotency path verified:
- `tests/integration/test_tasks_hitl_route.py` (`accepted`/`ignored` behavior)

3. Reject during unstable runtime window
- Terminal event invariants and one-shot terminal behavior validated by graph resilience tests:
- `tests/unit/core/brain/test_graph_resilience.py`

## Findings
- Reject path does not resume execution.
- Reject persists terminal intent through cancelled status + reason.
- No bypass through duplicate submit (idempotency enforced).

## Evidence
- `Docs/Persian/QA/report/phase-04-test-run-fix-3.txt`
- `Docs/Persian/QA/report/phase-04-regression-phase01-03-fix-3.txt`
