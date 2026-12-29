# Section 4 - HITL Timeout Expire

Generated: 2026-02-20

## Coverage
- E2E timeout path: `tests/e2e/test_hitl_e2e.py::test_hitl_timeout_expire_emits_event_and_fails`
- Backend timeout worker ordering: `tests/unit/hitl/test_timeout_worker.py::test_enforce_expired_hitl_marks_status_and_emits_events`

## Results
- Backend timeout enforcement: PASS
- `hitl.expired` emitted: PASS
- terminal state emitted (`session.ended` in timeout worker flow): PASS
- Permanent pending state: not observed

## Evidence
- `Docs/Persian/QA/report/phase-05-e2e/hitl-e2e-suite.txt`
- `Docs/Persian/QA/report/phase-05-e2e/phase5-test-suite-run.txt`

## Verdict
PASS
