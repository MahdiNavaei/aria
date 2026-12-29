# Section 13 - Mandatory Fixes

Generated: 2026-02-20

## FIX P5-001 - Task lifecycle read-after-create stability when store is unavailable
- Root cause: task state could be lost when Redis/state-store was transiently unavailable.
- Patch: added in-process fallback task state cache in `src/aria/api/routes/tasks.py`.
- Validation:
  - `tests/integration/test_api.py::test_task_lifecycle_works_with_fallback_store`
  - `tests/e2e/test_real_browser.py::TestRealEndToEnd::test_api_task_lifecycle`

## FIX P5-002 - Expanded E2E HITL lifecycle coverage
- Added reject/timeout/double-click/concurrency tests in `tests/e2e/test_hitl_e2e.py`.
- Validation: `Docs/Persian/QA/report/phase-05-e2e/hitl-e2e-suite.txt`

## FIX P5-003 - Loop guard default tuning for real-world web extraction attempts
- Adjusted defaults in `src/aria/core/brain/coordination.py`:
  - `max_repeated_tool_signature` to 8
  - `max_repeated_state_signature` to 8
- Validation:
  - `Docs/Persian/QA/report/phase-05-e2e/loop-guard-fix-validation-3.txt`
- Outcome: Digikala real-world scenario still fails in this environment after 3 iterations.

## FIX P5-004 - Digikala real-world loop/model instability (continuation run)
- Iteration 1:
  - Root cause: repeated-tool loop detection was counting the same latest tool history item even when no new tool call happened.
  - Patch:
    - `src/aria/core/brain/coordination.py`: repeated tool signature now updates only when `execution_history` length increases.
    - `tests/unit/core/brain/test_latency_guardrails.py`: added non-new-record regression test and updated repeated-tool detection test.
  - Validation:
    - `Docs/Persian/QA/report/phase-05-e2e/loop-guard-and-ollama-fix-validation.txt`
    - `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-4.txt`
  - Result: failure mode shifted to repeated state signature during retry cycles.

- Iteration 2:
  - Root cause: state signature omitted progress counters (retry/plan/step/todo), causing false-positive repeated-state detection during active retry/replan.
  - Patch:
    - `src/aria/core/brain/coordination.py`: state signature now includes `retry_count`, `plan_attempts`, `total_steps_executed`, `todo_revision`.
    - `tests/unit/core/brain/test_coordination_guardrails.py`: added retry-progress state-signature regression test.
  - Validation:
    - `Docs/Persian/QA/report/phase-05-e2e/loop-guard-and-ollama-fix-validation.txt`
    - `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-5.txt`
  - Result: run progressed further, then failed with `max_plan_attempts_exceeded` and intermittent `aria-eye` runner failures.

- Iteration 3:
  - Root cause: transient `aria-eye` 500/resource errors were not treated as retryable; vision model resource profile remained unstable under long-horizon scenario.
  - Patch:
    - `src/aria/core/llm/ollama.py`: expanded retryable markers to include transient 500/resource/internal-error runner failures.
    - `config/llm.yaml`: reduced eye model load profile (`num_batch: 64`, `num_gpu: 1`) to lower runtime pressure.
    - `tests/unit/test_ollama_client_fallback.py`: added retryable-500/resource regression test.
  - Validation:
    - `Docs/Persian/QA/report/phase-05-e2e/loop-guard-and-ollama-fix-validation.txt`
    - `Docs/Persian/QA/report/phase-05-e2e/final-validation-after-fixes-2.txt`
    - `Docs/Persian/QA/report/phase-05-e2e/performance-budget-probe-post-fix.txt`
    - `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-6-timeboxed.txt`
  - Result: Digikala scenario remained unstable and timed out in timeboxed execution.

## Verdict
PARTIAL/BLOCKED (web extraction blocker remains)
