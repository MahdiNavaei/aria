# Phase 04 Context Understanding

## Input Blueprints
- `Docs/Persian/QA/ARIA_QA_Phase_03_Safety_Envelope_Audit.md`
- `Docs/Persian/QA/ARIA_QA_Phase_04_Chaos_Concurrency_Torture.md`

## Context Loading Evidence
- Command log: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs/phase04_context_load.log`
- Summary: `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs/phase04_context_summary.json`
- Inventories:
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs/phase04_context_docs_inventory.json`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs/phase04_context_root_phase_reports.json`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs/phase04_context_qa_reports.json`

## Environment Snapshot
- Repo root: `D:\Projects\WorkFinder`
- Python: `3.13.10`
- PowerShell: `7.5.4`
- Commit SHA: `58c7269fc939719a6ff2a503ab74ddf80db2f781`
- Chaos seed (run-1/run-2): `4040`

## Key Entrypoints Used for Chaos Phase
- API startup/wiring: `src/aria/api/main.py`
- WS lifecycle mapping: `src/aria/api/websocket/server.py`
- HITL timeout worker: `src/aria/hitl/timeout_worker.py`
- Kafka consumer path: `src/aria/adapters/kafka/consumer.py`
- Redis state engine: `src/aria/adapters/redis/state_store.py`
- Brain orchestration: `src/aria/core/brain/graph.py`
- MCP client runtime: `src/aria/core/mcp/client.py`

## Tooling Map
- Orchestrator: `scripts/qa_phase4_chaos_orchestrator.py`
- Run comparator: `scripts/qa_phase4_compare_runs.py`
- Context collector: `scripts/qa_phase4_context_load.py`
- Script copies (immutable evidence pack):
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_chaos_orchestrator.py`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_compare_runs.py`
  - `Docs/Persian/QA/report/Phase-04-Chaos/artifacts/scripts/qa_phase4_context_load.py`

## Risk Boundaries for This Run
- Service restart scenarios executed in `simulated` mode (safe local harness; no destructive infra action).
- No safety/HITL policy gates were bypassed.
- Determinism proof is based on two full suite executions with the same seed and normalized fingerprints.
