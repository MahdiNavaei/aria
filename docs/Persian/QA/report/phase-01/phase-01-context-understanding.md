# Phase 01 - Context Understanding (Upgrade Baseline)

- Generated: 2026-02-22
- Repository: `D:\Projects\WorkFinder`
- Branch: `qa/phase-5-execution-0112041250-125056`
- Commit SHA (workspace baseline): `58c7269fc939719a6ff2a503ab74ddf80db2f781`

## 1) Mandatory Context Read Evidence

### 1.1 Recursive Docs/Persian Read
- Inventory: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_docs_persian_inventory.json`
- Counts: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_inventory_counts.json`
  - `docs_count = 391`
- Lifecycle keyword mining:
  - `match_count = 8937`
  - `unique_files = 356`
  - Artifact: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_docs_persian_lifecycle_hits.json`

### 1.2 Root Reports Read
- Inventory: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_root_reports_inventory.json`
- Counts:
  - `root_reports_count = 33`
- Lifecycle keyword mining:
  - `match_count = 1006`
  - `unique_files = 30`
  - Artifact: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_root_reports_lifecycle_hits.json`

### 1.3 Existing QA Outputs Read
- Initial inventory at Phase01 start:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_existing_qa_report_inventory.json`

### 1.4 Historical QA Extract
- Artifacts:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_historical_qa_phase01_04_extract.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/context_historical_qa_phase01_04_extract_counts.json`

## 2) Architecture Summary (Brain / Eye / Hand + Event Fabric)

### 2.1 Brain lifecycle orchestration
- Entrypoint: `src/aria/core/brain/graph.py`
- Canonical state model: `src/aria/core/brain/state.py`
- Nodes: planner, observer, reasoner, executor, hitl.
- Terminal lifecycle enforcement: `Brain.run()` finally block with `terminal_emit_count` invariant.

### 2.2 Hand boundary
- Execution boundary: `src/aria/core/hand/executor.py`
- Capability-first execution + runtime guardrails enforced in Hand/adapter layer.

### 2.3 Eye / UI projection
- WS projection + lifecycle reducer:
  - `src/aria/api/websocket/server.py`
- Screenshot mapping: `eye.perception.completed -> screenshot`.

### 2.4 Event fabric
- Envelope/event enum: `src/aria/models/events/envelope.py`
- Emission facade/context: `src/aria/utils/events.py`
- Kafka mapping: `src/aria/adapters/kafka/event_bus.py`
- Consumer path: `src/aria/adapters/kafka/consumer.py`

### 2.5 Redis + HITL semantics
- Redis state + HITL CAS/fencing:
  - `src/aria/adapters/redis/state_store.py`
  - `src/aria/core/brain/nodes/hitl.py`
  - `src/aria/hitl/timeout_worker.py`

## 3) Known Historical Lifecycle Bugs

1. HITL race safety weak-proof in early baseline (closed in V2 hardening).
  - Evidence: `BRAIN_REFACTOR_REPORT_V2.md`
2. Timeout worker multi-worker duplication risk (closed via leader + atomic CAS).
  - Evidence: `HITL_WIRING_HARDENING_REPORT_V2.md`
3. Terminal transition correctness gaps around Redis/HITL concurrency (closed via fencing + CAS).
  - Evidence: `PHASE1_REDIS_STATE_HITL_CORRECT_BY_CONSTRUCTION_REPORT.md`

## 4) Lifecycle Invariants (Phase01 Formal Set)

- I1: exactly-once `session.started` per run_id.
- I2: exactly-once `session.ended` per run_id.
- I3: no event after `session.ended`.
- I4: respond-only success has `assistant.message` before `session.ended`.
- I5: terminal state implies valid `session.ended`.
- I6: no early-return bypass before terminal emit + cleanup.
- I7: HITL pause creates deterministic checkpoint.
- I8: approve resumes correct path, no premature end.
- I9: reject is irreversible.
- I10: boot order hashes are stable across 5 restarts.

## 5) Modules Implementing Transitions and Emits

### 5.1 Lifecycle transitions
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/reasoner.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/nodes/hitl.py`

### 5.2 Lifecycle/event emissions
- `src/aria/core/brain/graph.py`
  - `session.started`, `assistant.message`, `session.ended`, `agent.error`
- `src/aria/core/brain/nodes/hitl.py`
  - `human.action.received`, `human.feedback.received`, `hitl.expired`
- `src/aria/hitl/timeout_worker.py`
  - `hitl.expired` (when CAS `changed=true`)

### 5.3 WS lifecycle mapping
- `src/aria/api/websocket/server.py`
  - `_map_event_to_ws_message`
  - `_reduce_lifecycle_snapshot`

## 6) Baseline Before Upgrade (Recorded for Comparison)

Pre-upgrade Phase01 evidence snapshots:
- Old boot proof had only hook-order hash (no dependency-order hash):
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json` (older revision)
- Old respond-only fingerprint sequence did not include canonical `assistant.message`:
  - prior pattern: `session.started -> session.ended`
- No explicit adversarial C1/C2 tests for forced double terminal emit attempts.

## 7) Phase 1 Upgrade Plan

### Upgrade A (Boot determinism, dependency-level milestones)
- Add deterministic dependency milestones:
  - `redis.connected`, `redis.ready_write`
  - `kafka.connected`, `kafka.consumer.ready`, `kafka.producer.ready` (equivalent mode for local backend)
  - `mcp.registry.loaded`, `mcp.sandbox.ready`
- Acceptance:
  - both `hook_order_hash` and `dependency_order_hash` consistent across 5 runs.

### Upgrade B (Canonical assistant.message sequencing)
- Additive runtime event:
  - emit `assistant.message` before `session.ended` for respond-only/terminal message flows.
- Update WS mapping and fingerprint assertions.
- Acceptance:
  - respond-only sequence includes `assistant.message` before `session.ended`.

### Upgrade C (Adversarial duplicate terminal emit proofs)
- Add deterministic adversarial tests:
  - C1 sequential double terminalization attempt.
  - C2 race-like concurrent terminal emit attempt.
- Acceptance:
  - exactly one `session.ended` emitted; duplicate attempts suppressed deterministically.

## 8) Upgrade Outcome Snapshot

After implementing A/B/C:
- `assistant.message` is now emitted and mapped in WS.
- Dual boot hash proofs generated and stable:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`
- Adversarial tests are present and passing:
  - `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py`

