# Phase 04 Fault Injection Tooling

## Implemented Toolchain
- Chaos orchestrator:
  - `scripts/qa_phase4_chaos_orchestrator.py`
  - copied evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_chaos_orchestrator.py`
- Context loader:
  - `scripts/qa_phase4_context_load.py`
  - copied evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_context_load.py`
- Determinism comparator:
  - `scripts/qa_phase4_compare_runs.py`
  - copied evidence: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_compare_runs.py`

## What the Orchestrator Produces
- WS traces:
  - `artifacts/run-*/ws/ws_trace.json`
- Kafka traces and restart probe logs:
  - `artifacts/run-*/kafka/kafka_trace.json`
  - `artifacts/run-*/kafka/phase04_kafka_restart.log`
- Redis snapshots and restart probe logs:
  - `artifacts/run-*/redis/redis_snapshot.json`
  - `artifacts/run-*/redis/phase04_redis_restart.log`
- DB state snapshot:
  - `artifacts/run-*/db/db_snapshot.json`
- Metrics:
  - `artifacts/run-*/metrics/metrics.json`
- Fingerprints:
  - `artifacts/run-*/fingerprints/*.json`
  - `artifacts/run-*/fingerprints/suite-hash.txt`
  - `artifacts/run-*/fingerprints/index.json`
- Orchestrator logs:
  - `artifacts/run-*/logs/phase04_orchestrator.log`
  - `artifacts/run-*/logs/scenario_meta.json`

## Service Control Helpers
- Implemented inside orchestrator (`_service_helper`):
  - Kafka restart event (`kafka_restart_simulated`)
  - Redis restart event (`redis_restart_simulated`)
- Evidence:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-1/logs/phase04_orchestrator.log`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/run-2/logs/phase04_orchestrator.log`

## Additional Fault-Path Tests Triggered by Tooling
- D: `tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py`
- E: `tests/integration/test_hitl_timeout_chaos_latency_failures.py`
- F: `tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot`
- G: `tests/unit/mcp/test_client.py::test_tool_timeout_is_typed_and_persisted`
- G: `tests/unit/mcp/test_client.py::test_connect_failure_returns_false_and_disconnect_all_cleans_up`
- H: `tests/unit/test_ollama_client_fallback.py::test_generate_times_out_and_raises_transient`
