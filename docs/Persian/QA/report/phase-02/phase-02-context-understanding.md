# Phase 02 - Context Understanding (Event Fabric Integrity)

## 1) Execution Context

- Repository: `D:/Projects/WorkFinder`
- Branch: `qa/phase-5-execution-0112041250-125056`
- Commit: `58c7269fc939719a6ff2a503ab74ddf80db2f781`
- Runtime: `Python 3.13.10`, `pytest 9.0.2`
- Phase target: `Docs/Persian/QA/ARIA_QA_Phase_02_Event_Fabric_Integrity.md`

## 2) Mandatory Context Load Evidence

Context load was executed with:
- `scripts/qa_phase2_context_load.py`
- Command log: `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_context_reload.log`

Machine-readable context summary:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/context_keyword_summary.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_rerun_summary.json`

Context totals (latest snapshot):

| Metric | Value |
|---|---:|
| `docs_inventory_count` | 500 |
| `root_report_count` | 33 |
| `qa_report_inventory_count` | 102 |
| `docs_event_fabric_total_matches` | 15188 |
| `root_event_fabric_total_matches` | 1762 |
| `qa_event_fabric_total_matches` | 7676 |

## 3) Event Topology (Kafka + WS + Redis)

Topology artifact:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/diagrams/event_fabric_topology.mmd`
- SHA256: `cd665850244a21b6151f8bd819c53cb0f758e1a64183d680c376058ec6146b76`

Canonical flow (implemented):
- Brain emits lifecycle events through `EventEmitter` and Kafka mapping in `src/aria/adapters/kafka/event_bus.py:69`.
- Kafka consumer enforces retry/DLQ/idempotency paths in `src/aria/adapters/kafka/consumer.py:73` and `src/aria/adapters/kafka/consumer.py:510`.
- WS server maps envelopes into UI contracts in `src/aria/api/websocket/server.py:409`.
- Redis state (session/HITL/locks/idempotency/retry markers) is managed in `src/aria/adapters/redis/state_store.py:91`.

## 4) Redis Key Taxonomy Summary (Audit Table)

Source:
- Contract: `contracts/redis/key_taxonomy.yml`
- Snapshot: `docs/Persian/QA/report/phase-02/artifacts/phase-02/redis/key-snapshots/redis_key_taxonomy_contract.json`

| Family | Prefix | TTL Required | Default TTL (s) | Owner | Retention Strategy |
|---|---|---|---:|---|---|
| `session` | `session` | yes | 86400 | `brain_hitl` | `rolling_ttl` |
| `memory` | `memory` | yes | 14400 | `memory` | `bounded_list` |
| `cache` | `cache` | yes | 3600 | `core_cache` | `ttl_cache` |
| `flag` | `flag` | no | 600 | `runtime` | `toggle` |
| `hitl` | `aria:hitl` | no | null | `hitl` | `indexed_pending_set_zset` |
| `idempotency` | `idempotency` | yes | 3600 | `hand_executor` | `ttl_record` |
| `lock` | `aria:lock` | yes | 30 | `distributed_locking` | `short_lease` |
| `fence` | `aria:fence` | no | null | `distributed_locking` | `monotonic_counter` |
| `retry` | `aria:retry` | yes | 600 | `event_fabric_reliability` | `bounded_retry_queue_with_marker` |

## 5) WS Event Contract Summary

Contract artifact:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/ws/reconnect/ws_event_contract_map.json`
- SHA256: `7bce68c024cbc254a2316f23336e8159669169bcad538ad52946c25adc0d8273`

| Event Type | WS Type | Mapping Code |
|---|---|---|
| `session.started` | `status` | `src/aria/api/websocket/server.py:477` |
| `assistant.message` | `assistant.message` | `src/aria/api/websocket/server.py:463` |
| `session.ended` | `status` | `src/aria/api/websocket/server.py:477` |
| `human.action.received` | `hitl.pending_created` | `src/aria/api/websocket/server.py:432` |
| `human.feedback.received` | `event` | `src/aria/api/websocket/server.py:409` |
| `hitl.expired` | `hitl.expired` | `src/aria/api/websocket/server.py:456` |

## 6) Source-of-Truth Definition (Run/Session State)

Phase-02 source-of-truth layers (explicit):

1. Runtime terminal state is produced in Brain graph run pipeline:
- `src/aria/core/brain/graph.py:493`
- `src/aria/core/brain/graph.py:509`

2. Durable orchestration persistence is LangGraph async SQLite checkpointer (equivalent DB persistence):
- `src/aria/core/brain/graph.py:249`
- `src/aria/core/brain/graph.py:260`
- Path: `data/checkpoints/brain.db`

3. Redis is operational state cache and concurrency control layer (session, HITL, lease, CAS):
- `src/aria/adapters/redis/state_store.py:290`
- `src/aria/adapters/redis/state_store.py:451`
- `src/aria/adapters/redis/state_store.py:1264`

4. WS-visible state is a deterministic projection of event envelopes + lifecycle reducer:
- `src/aria/api/websocket/server.py:301`
- `src/aria/api/websocket/server.py:409`

5. For this QA phase, `consistency/run-snapshots/*/db.json` uses the canonical phase-01 state-machine projection as DB-equivalent snapshot input for deterministic comparison.

## 7) Known Historical Event-Fabric Failures Relevant to Phase 2

1. Missing taxonomy family for retry keys (fixed in this phase as `P2-001`):
- Before: `phase02_unit_fabric.log` reported `missing_from_taxonomy: ["retry"]`.
- After: `phase02_check_redis_taxonomy.log` reports `pass: true`.

2. Batch-order flake in DLQ replay test due global breaker state leakage (fixed in this phase as `P2-002`):
- Before: `phase02_suite_integration_kafka_dlq.log` (1 failed).
- After: `phase02_suite_integration_kafka_dlq_rerun.log` (3 passed).

3. Terminal/event ordering history already hardened in Phase-01 and reused here:
- `assistant.message` canonical sequencing and terminal exactly-once proofs in `Docs/Persian/QA/report/phase-01/phase-01-certificate.md`.

## 8) Phase 2 Upgrade Plan (Executed)

- Workstream A: Kafka integrity evidence pack + invariants K1..K6.
- Workstream B: Redis integrity evidence pack + invariants R1..R4.
- Workstream C: WS contract/trace/replay evidence + invariants W1..W4.
- Workstream D: Cross-system triplet comparator + invariant C1.
  - Comparator v2 now checks `status`, `terminal_reason`, and timestamp alignment tolerance (`2000ms`).
- Fix policy: Any failure tagged P2-xxx with before/after evidence, regression test, changed-file reasoning.

Execution artifacts root:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/`
