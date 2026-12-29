# Phase 01 - Fixes Log (Upgrade A/B/C)

## 1) Summary
این سند صرفاً Fixهای ارتقاء Phase01 را ثبت می‌کند (A/B/C).  
رویکرد: حداقل تغییر additive، بدون تضعیف safety/HITL gate.

## 2) Issue List

### P1-UA-001 - Boot proof lacked dependency-level readiness ordering
- Severity: HIGH
- Status: Resolved

#### Before Evidence
- Boot proof فقط hook-order داشت (dependency hash وجود نداشت):
  - Historical checkpoint: `AGENTS.md` section `[27.4]`
  - Historical report state: previous `phase-01-boot-determinism.md` (pre-upgrade narrative)

#### Fix Applied
- Reworked `scripts/qa_phase1_boot_determinism.py`:
  - Added dependency milestones:
    - `redis.connected`, `redis.ready_write`
    - `kafka.connected`, `kafka.consumer.ready`, `kafka.producer.ready`
    - `mcp.registry.loaded`, `mcp.sandbox.ready`
  - Added dual hash proof outputs:
    - hook order hash
    - dependency order hash
  - Added fingerprint-side boot hash artifact:
    - `fingerprints/boot_order_hashes.json`

#### After Evidence
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`
  - `hook_hash_consistent = true`
  - `dependency_hash_consistent = true`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`
  - both hash sets stable across 5 runs

#### Regression Tests / Proof
- `tests/unit/scripts/test_qa_phase1_scripts.py::test_phase01_boot_script_hash_is_consistent`
- `phase01_targeted_suite.log`: PASS

---

### P1-UB-001 - Canonical assistant.message sequencing was missing
- Severity: HIGH
- Status: Resolved

#### Before Evidence
- Respond-only fingerprint order lacked `assistant.message`:
  - Historical checkpoint: `AGENTS.md` section `[27.4]`
  - prior order: `session.started -> session.ended`

#### Fix Applied
- Added `EventType.ASSISTANT_MESSAGE` in `src/aria/models/events/envelope.py`.
- Added additive emit in `src/aria/core/brain/graph.py` before `session.ended` when `last_response` exists.
- Added WS mapping in `src/aria/api/websocket/server.py` (`assistant.message`).
- Added Kafka topic mapping in `src/aria/adapters/kafka/event_bus.py`.
- Updated fingerprint assertions in `scripts/qa_phase1_generate_fingerprints.py`.

#### After Evidence
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/index.json`
  - respond-only order: `session.started -> assistant.message -> session.ended`
- `tests/integration/test_websocket.py::test_websocket_maps_assistant_message_event` PASS

#### Regression Tests / Proof
- `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
- `tests/unit/core/brain/test_graph_resilience.py`
- `tests/unit/scripts/test_qa_phase1_scripts.py`

---

### P1-UC-001 - No explicit adversarial tests for duplicate terminal emit attempts
- Severity: HIGH
- Status: Resolved

#### Before Evidence
- No dedicated C1/C2 tests existed for forced double terminal emit attempts.
- Historical gap recorded in upgrade baseline (`phase-01-context-understanding.md`, section `Baseline Before Upgrade`).

#### Fix Applied
- Added QA-only deterministic adversarial hooks in `src/aria/core/brain/graph.py`:
  - `ARIA_QA_FORCE_DOUBLE_TERMINAL_EMIT`
  - `ARIA_QA_FORCE_TERMINAL_EMIT_RACE`
- Added tests:
  - `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py`
    - C1: sequential double terminalization attempt
    - C2: race-like concurrent attempt

#### After Evidence
- `phase01_targeted_suite.log`: C1/C2 PASS
- `phase01_hitl_race_matrix.log`: includes terminal adversarial checks PASS
- Runtime invariant preserved: exactly one `session.ended`.

#### Regression Tests / Proof
- `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py`

---

### P1-UA-002 - Boot readiness latency variance was not explicitly tracked
- Severity: MEDIUM
- Status: Resolved

#### Before Evidence
- `boot_hash_summary.json` only exposed raw timings and p50/p95; no explicit watch/alert status.

#### Fix Applied
- Extended `scripts/qa_phase1_boot_determinism.py` with advisory watch metric:
  - `boot_readiness_variance_watch.status` (`ok|watch`)
  - triggered rules (`p95_to_p50_ratio`, `spread_ms`)
  - thresholds and computed ratio/spread values
- Added auditable readiness definition catalog:
  - `dependency_readiness_definitions`

#### After Evidence
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`
  - contains `boot_readiness_variance_watch`
  - contains `dependency_readiness_definitions`
- `Docs/Persian/QA/report/phase-01/phase-01-boot-determinism.md`
  - section `Boot Readiness Variance Watch (Advisory)`
  - section `Auditable readiness definitions`

#### Regression Tests / Proof
- `tests/unit/scripts/test_qa_phase1_scripts.py::test_phase01_boot_script_hash_is_consistent`

---

### P1-UC-002 - HITL fingerprint scope could be misread as full lifecycle
- Severity: MEDIUM
- Status: Resolved

#### Before Evidence
- `fingerprints/index.json` for HITL scenarios showed only HITL events without machine-readable scope tag.

#### Fix Applied
- Extended fingerprint schema in `scripts/qa_phase1_generate_fingerprints.py`:
  - added `canonical_scope` per scenario
  - added `lifecycle_validation` reference text per scenario
- HITL scenarios now explicitly marked `canonical_scope = hitl_subsequence`.

#### After Evidence
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/index.json`
  - HITL scenarios include `canonical_scope: hitl_subsequence`
- `Docs/Persian/QA/report/phase-01/phase-01-emit-determinism.md`
  - section `Fingerprint Harness + Scope` explicitly documents HITL scope boundary

#### Regression Tests / Proof
- `tests/unit/scripts/test_qa_phase1_scripts.py::test_phase01_fingerprint_script_generates_required_scenarios`

## 3) File List (Upgrade A/B/C + Feedback Closure)

- Runtime/Event:
  - `src/aria/core/brain/graph.py`
  - `src/aria/models/events/envelope.py`
  - `src/aria/adapters/kafka/event_bus.py`
  - `src/aria/api/websocket/server.py`
- Scripts:
  - `scripts/qa_phase1_boot_determinism.py`
  - `scripts/qa_phase1_generate_fingerprints.py`
- Tests:
  - `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
  - `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py`
  - `tests/unit/core/brain/test_graph_resilience.py`
  - `tests/unit/scripts/test_qa_phase1_scripts.py`
  - `tests/unit/adapters/test_kafka_event_bus.py`
  - `tests/integration/test_websocket.py`
- Reports:
  - `Docs/Persian/QA/report/phase-01/phase-01-boot-determinism.md`
  - `Docs/Persian/QA/report/phase-01/phase-01-emit-determinism.md`
  - `Docs/Persian/QA/report/phase-01/phase-01-fixes.md`
- Diff artifacts:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/diffs/phase01_upgrade_diff_summary.md`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/diffs/phase01_upgrade.patch`

## 4) Risk of Change

- Architecture redesign: None.
- Change model: additive + backward-compatible.
- Compatibility:
  - `session.ended.last_response` kept.
  - `assistant.message` added without removing prior fields.
- Residual risk: LOW.
