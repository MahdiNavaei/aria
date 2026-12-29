# Digikala RCA Code Path Map (Phase 7 Scenario 2)

## Function-by-function path from scenario prompt to failure
1. Scenario harness initializes shadow fetch + runtime diagnostics + test overrides.
- `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/run_phase7_scenario2_digikala.py:420`
- diagnostics summaries persisted into manifest at `.../run_phase7_scenario2_digikala.py:1433-1460`

2. Harness injects test-scoped judge approvals (not teacher critiques).
- `run_phase7_scenario2_digikala.py:860-903`

3. Harness patches BrowserAdapter execution path for `web.agent` and routes it into a scenario-specific bridge.
- `run_phase7_scenario2_digikala.py:1281-1292`

4. `ExecutorNode` executes normal hand path and then applies Phases 43-53 annotations post-execution.
- `src/aria/core/brain/nodes/executor.py:845-972`

5. Phase7 `web.agent` bridge flow (scenario-specific failure path)
- search snapshot extraction: `run_phase7_scenario2_digikala.py:1039-1045`
- candidate heuristic selection: `run_phase7_scenario2_digikala.py:1054-1068`
- candidate navigation + second extraction: `run_phase7_scenario2_digikala.py:1069-1113`
- seller probes (click/scroll + extraction): `run_phase7_scenario2_digikala.py:1115-1245`
- hard fail on zero rows: `run_phase7_scenario2_digikala.py:1251-1268`

6. Shared helper functions used by the bridge
- `_pick_best_target_link(...)`: `scripts/e2e/run_windows_real_world_scenarios.py:876-915`
- `_extract_offers_from_snapshot_with_llm(...)`: `scripts/e2e/run_windows_real_world_scenarios.py:927-975`

7. Hand contract mapping of bridge fail -> `ExecutionResult.success=False`
- `src/aria/core/hand/contracts.py:50-88`

8. Executor failure branch -> retry/replan loop
- `src/aria/core/brain/nodes/executor.py:1269-1330`

9. Planner terminal stop (`max_plan_attempts_exceeded`)
- `src/aria/core/brain/nodes/planner.py:178-196`

10. QA verifier + report assembler taxonomy paths
- shadow mismatch in verifier: `Docs/Persian/QA/report/Phase-07-RealWorld/verify_digikala.py:247-323`
- inferred deadlock in assembler: `Docs/Persian/QA/report/Phase-07-RealWorld/scripts/assemble_phase7_reports.py:176-215`

## Why Phases 43-53 do not compensate
- They annotate `ExecutionResult` after `HandExecutor.execute(...)` returns (`executor.py:884-972`).
- Once the bridge emits `CapabilityResult.fail("phase7_test_web_agent_bridge_no_rows")`, executor enters the generic step-failure path (`executor.py:1269-1330`).
- `semantic_outcome` marks failed execution as `semantic_reason="execution_failed"` (`src/aria/core/brain/semantic_outcome.py:48-50`), and `unified_failure_classifier` categorizes it but does not repair it (`src/aria/core/brain/unified_failure_classifier.py:28-45`).

## Anti-bot/captcha path inspected (not first root cause here)
- Observation payload carries `has_captcha`: `src/aria/adapters/browser/adapter.py:1386-1396`
- Browser anti-bot fail path: `src/aria/adapters/browser/adapter.py:2478-2507`
- Executor anti-bot handling path: `src/aria/core/brain/nodes/executor.py:1031-1053`
- Scenario 2 diagnostics for this run show no `anti_bot_detected` event and no `has_captcha=true` evidence (see `payload_samples.json`).
