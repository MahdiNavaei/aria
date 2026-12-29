# Brain Regression and Chaos Validation

## Executed Suites

1. Targeted Brain/unit regression
- Command: `python -m pytest -q tests/unit/test_hitl_node.py tests/unit/hitl/test_timeout_worker.py tests/unit/test_planner.py tests/unit/test_reasoner.py tests/unit/test_observer.py tests/unit/test_executor.py tests/unit/core/brain/test_graph_resilience.py tests/unit/core/brain/test_observe_before_act.py tests/unit/adapters/test_kafka_event_bus.py tests/unit/test_state.py`
- Evidence: `docs/persian/QA/report/brain-regression-unit.txt`
- Result: `43 passed`

2. Core Brain suite
- Command: `python -m pytest -q tests/unit/core/brain`
- Evidence: `docs/persian/QA/report/brain-core-suite.txt`
- Result: `29 passed`

3. Performance/loop guardrails
- Command: `python -m pytest -q tests/unit/core/brain/test_latency_guardrails.py tests/unit/core/brain/test_coordination_guardrails.py`
- Evidence: `docs/persian/QA/report/brain-performance-guardrails.txt`
- Result: `12 passed`

4. Security/policy re-check
- Command: `python -m pytest -q tests/unit/core/security/test_permissions.py tests/integration/test_safety_integration.py`
- Evidence: `docs/persian/QA/report/brain-security-recheck.txt`
- Result: `13 passed`

5. Teacher/Judge re-check
- Command: `python -m pytest -q tests/unit/teacher_judge tests/unit/teacher`
- Evidence: `docs/persian/QA/report/brain-teacher-judge-recheck.txt`
- Result: `50 passed`

## Chaos Scenarios Required by Mission

1. Respond-only stress loop
- Method: repeated single-test loop 20 runs.
- Evidence: `docs/persian/QA/report/brain-respond-only-stress-loop.txt`
- Result: `20/20 pass`

2. HITL chaos
- Command: `ARIA_RUN_E2E=1 python -m pytest -q tests/e2e/test_hitl_e2e.py`
- Evidence: `docs/persian/QA/report/brain-chaos-hitl-e2e-enabled.txt`
- Result: `5 passed`

3. WS disconnect/reconnect mid-run
- Command: `python -m pytest -q tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot`
- Evidence: `docs/persian/QA/report/brain-ws-reconnect-midrun.txt`
- Result: `1 passed`

4. Multi-run concurrency
- Command: `ARIA_RUN_E2E=1 python -m pytest -q tests/e2e/test_hitl_e2e.py::test_hitl_concurrency_isolation_for_five_sessions`
- Evidence: `docs/persian/QA/report/brain-concurrency-hitl.txt`
- Result: `1 passed`

5. Restart/recovery mid-run behavior
- Covered by websocket reconnect recovery snapshot test above.
- Evidence: `docs/persian/QA/report/brain-ws-reconnect-midrun.txt`
- Result: pass.

6. Forced exception injection
- Command: `python -m pytest -q tests/unit/core/brain/test_graph_resilience.py::test_brain_run_returns_failed_state_on_unhandled_exception`
- Evidence: `docs/persian/QA/report/brain-forced-exception-injection.txt`
- Result: `1 passed`

## Determinism Outcome
- No nondeterministic failure observed in executed suites.
- No multiple terminal emit observed.
- No HITL double-response acceptance observed.
