# Phase 04 Regression Suite

## Full Chaos Runs
1. `.\.venv\Scripts\python.exe scripts/qa_phase4_chaos_orchestrator.py --repo-root . --phase-dir Docs/Persian/QA/report/Phase-04-Chaos --run-label run-1 --seed 4040 --service-mode simulated`
2. `.\.venv\Scripts\python.exe scripts/qa_phase4_chaos_orchestrator.py --repo-root . --phase-dir Docs/Persian/QA/report/Phase-04-Chaos --run-label run-2 --seed 4040 --service-mode simulated`
3. `.\.venv\Scripts\python.exe scripts/qa_phase4_compare_runs.py --repo-root . --phase-dir Docs/Persian/QA/report/Phase-04-Chaos`

Command evidence:
- `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_run1_command.log`
- `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/phase04_run2_command.log`
- `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/diffs/phase04_compare_command.log`

## Scenario-Specific Test Probes (Executed by Orchestrator)
- Kafka dedupe/restart guard:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/kafka/phase04_kafka_restart.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/kafka/phase04_kafka_restart.log`
- Redis/HITL chaos timeout:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/redis/phase04_redis_restart.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/redis/phase04_redis_restart.log`
- WS reconnect storm probe:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/ws/phase04_ws_disconnect_storm.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/ws/phase04_ws_disconnect_storm.log`
- MCP freeze/timeout probe:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_mcp_freeze.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/phase04_mcp_freeze.log`
- LLM latency spike probe:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_llm_latency_spike.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/phase04_llm_latency_spike.log`

## Regression Verdict
- All mandatory probes and full runs passed.
