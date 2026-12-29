# Phase 04 Results — Run 1

## Environment
- Run label: `run-1`
- Seed: `4040`
- Service mode: `simulated`
- Command log: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_run1_command.log`
- Orchestrator log: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_orchestrator.log`
- Fingerprint index: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/fingerprints/index.json`

## Scenario-by-Scenario Outcome
1. A (30 sequential respond-only): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/fingerprints/index.json`
2. B (20 concurrent mixed): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/fingerprints/index.json`
3. C (10 simultaneous HITL): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/fingerprints/index.json`
4. D (Kafka restart mid-run): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/kafka/phase04_kafka_restart.log`
5. E (Redis restart mid-HITL): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/redis/phase04_redis_restart.log`
6. F (WS disconnect storm): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/ws/phase04_ws_disconnect_storm.log`
7. G (MCP freeze): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_mcp_freeze.log`
8. H (LLM latency spike): PASS
   - Evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_llm_latency_spike.log`

## Run-1 Core Metrics
- run_total: 65
- completion_rate: 1.0
- stuck_run_count: 0
- orphan_decision_count: 0
- duplicate_execution_count: 0
- missing_terminal_emit_count: 0
- Source: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/metrics/metrics.json`

## Event/State Snapshots
- WS trace: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/ws/ws_trace.json`
- Kafka trace: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/kafka/kafka_trace.json`
- Redis snapshot: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/redis/redis_snapshot.json`
- DB snapshot: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/db/db_snapshot.json`

## Run-1 Suite Hash
- `a5d735792f8ce9e56a180e948f5f8951b2a517508d4dd2d24e8d501cd9602f63`
