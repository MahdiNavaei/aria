# Section 3 - HITL Reject Flow

Generated: 2026-02-20

## Coverage
- Reject transition: `tests/e2e/test_hitl_e2e.py::test_hitl_reject_flow_returns_cancelled`
- Reject API acceptance path: `tests/integration/test_tasks_hitl_route.py`

## Results
- Reject terminates run (`task_status=cancelled`): PASS
- No resume on reject path: PASS
- Decision path logged via human feedback events and task state update: PASS in verified scope

## Evidence
- `Docs/Persian/QA/report/phase-05-e2e/hitl-e2e-suite.txt`
- `Docs/Persian/QA/report/phase-05-e2e/phase5-test-suite-run.txt`

## Verdict
PASS
