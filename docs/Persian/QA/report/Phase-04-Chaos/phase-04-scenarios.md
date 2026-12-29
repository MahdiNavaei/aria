# Phase 04 Scenarios

## Scenario Matrix
1. A — 30 sequential respond-only
   - Trigger: orchestrator synthetic lifecycle generator
   - Concurrency: 1
   - Fault timing: none
   - Expected: complete, no duplicates, no missing terminal
2. B — 20 concurrent mixed
   - Trigger: orchestrator async mixed set (`respond/web/hitl`)
   - Concurrency: 20
   - Fault timing: concurrent terminalization pressure
   - Expected: no stuck, no cross-run corruption
3. C — 10 simultaneous HITL
   - Trigger: orchestrator HITL decision storm (approve/reject/expire)
   - Concurrency: 10
   - Fault timing: simultaneous decision paths
   - Expected: no orphan decision, exactly-once terminal per run
4. D — Kafka restart mid-run (simulated restart + real dedupe test)
   - Trigger: restart helper + `tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py`
   - Expected: no duplicate side effect
5. E — Redis restart mid-HITL (simulated restart + chaos timeout test)
   - Trigger: restart helper + `tests/integration/test_hitl_timeout_chaos_latency_failures.py`
   - Expected: explicit timeout terminal, no silent corruption
6. F — WS disconnect storm
   - Trigger: `tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot`
   - Expected: reconnect path recovers status; terminal visible
7. G — MCP freeze
   - Trigger: MCP timeout + cleanup tests
   - Expected: timeout typed, cleanup path works
8. H — LLM latency spike
   - Trigger: `tests/unit/test_ollama_client_fallback.py::test_generate_times_out_and_raises_transient`
   - Expected: transient timeout classification handled

## Scenario Evidence Paths
- Orchestrator command logs:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_run1_command.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/phase04_run2_command.log`
- Scenario metadata:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/scenario_meta.json`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/scenario_meta.json`

## Abort Criteria
- Any scenario returns nonzero test RC for D..H
- Any of:
  - stuck_run_count > 0
  - orphan_decision_count > 0
  - duplicate_execution_count > 0
  - missing_terminal_emit_count > 0
- run-1 vs run-2 determinism mismatch
