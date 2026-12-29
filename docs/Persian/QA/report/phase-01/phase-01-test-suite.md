# Phase 01 - Test Suite Evidence (Upgrade Rerun)

## 1) Environment

- Repository: `D:\Projects\WorkFinder`
- Branch: `qa/phase-5-execution-0112041250-125056`
- Python: `3.13.10`
- Pytest: `9.0.2`
- OS: `Windows 11 Pro`

## 2) Determinism Rules Applied

1. No external internet dependency in test paths.
2. Bounded waits (`asyncio.wait_for`), no unbounded sleep loops.
3. Fixed scenario IDs and deterministic payloads in Phase01 probes.
4. Machine-readable artifacts regenerated for every rerun.

## 3) Reproducible Commands (Executed)

### 3.1 Baseline targeted regression
```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/unit/core/brain/test_graph_resilience.py `
  tests/unit/test_hitl_node.py `
  tests/unit/hitl/test_timeout_worker.py `
  tests/integration/test_hitl_timeout_multi_worker.py `
  tests/integration/test_hitl_timeout_cas_with_response_race.py `
  tests/integration/test_websocket.py -q
```
- Result: `40 passed`
- Log: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_baseline_targeted_tests.log`

### 3.2 Upgraded Phase01 targeted suite
```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/unit/qa_phase1/test_phase01_state_machine_exhaustion.py `
  tests/integration/qa_phase1/test_phase01_hitl_race_matrix.py `
  tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py `
  tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py `
  tests/unit/core/brain/test_graph_resilience.py `
  tests/unit/test_hitl_node.py `
  tests/unit/hitl/test_timeout_worker.py `
  tests/integration/test_hitl_timeout_multi_worker.py `
  tests/integration/test_hitl_timeout_cas_with_response_race.py `
  tests/integration/test_websocket.py `
  tests/unit/scripts/test_qa_phase1_scripts.py `
  tests/unit/adapters/test_kafka_event_bus.py -q
```
- Result: `62 passed in 32.81s`
- Log: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_targeted_suite.log`

### 3.3 HITL + terminal adversarial race matrix
```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/integration/test_hitl_timeout_cas_with_response_race.py `
  tests/integration/test_lock_crash_restart_semantics.py `
  tests/unit/test_hitl_node.py::test_submit_hitl_response_idempotent_on_double_click `
  tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot `
  tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py -q
```
- Result: `6 passed`
- Log: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_hitl_race_matrix.log`

### 3.4 Fingerprint regeneration
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts/qa_phase1_generate_fingerprints.py `
  --out-dir Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints
```
- Result: `overall_pass=true`, `scenario_count=5`
- Log: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_fingerprint_generation.log`

### 3.5 Boot dual-hash regeneration
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts/qa_phase1_boot_determinism.py `
  --runs 5 `
  --out-dir Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot `
  --fingerprints-dir Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints
```
- Result: `hook_hash_consistent=true`, `dependency_hash_consistent=true`, `overall_pass=true`
- Log: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_boot_determinism.log`

## 4) Test Inventory (Upgrade Additions)

- `tests/integration/qa_phase1/test_phase01_terminal_emit_adversarial.py`
  - C1: forced sequential double terminalization
  - C2: forced race-like concurrent terminalization
- `tests/integration/qa_phase1/test_phase01_lifecycle_invariants.py`
  - respond-only now asserts `assistant.message` before `session.ended`
- `tests/unit/core/brain/test_graph_resilience.py`
  - additive `assistant.message` sequence/payload assertions
- `tests/unit/scripts/test_qa_phase1_scripts.py`
  - dual boot hash assertions + assistant.message fingerprint assertion
- `tests/unit/adapters/test_kafka_event_bus.py`
  - `assistant.message` topic mapping assertion
- `tests/integration/test_websocket.py`
  - assistant.message WS mapping assertion

## 5) PASS/FAIL Summary

| Suite | Result |
|---|---|
| Baseline targeted | PASS (40) |
| Upgraded Phase01 targeted | PASS (62) |
| HITL/terminal adversarial race matrix | PASS (6) |
| Fingerprint generator | PASS |
| Boot dual-hash generator | PASS |

No blocker failure remained in rerun.

## 6) Invariant Coverage Mapping

| Invariant | Evidence | Status |
|---|---|---|
| I1 | lifecycle invariants + fingerprints | PASS |
| I2 | lifecycle invariants + fingerprints | PASS |
| I3 | ordering assertions + fingerprints | PASS |
| I4 | `assistant.message` pre-end assertions + fingerprints | PASS |
| I5 | graph resilience terminal checks | PASS |
| I6 | static path audit + graph resilience | PASS |
| I7 | HITL node + integration tests | PASS |
| I8 | HITL approve tests | PASS |
| I9 | HITL reject/irreversible tests | PASS |
| I10 | dual boot hash proof | PASS |

## 7) Evidence Index

- Logs:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_baseline_targeted_tests.log`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_targeted_suite.log`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_hitl_race_matrix.log`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_fingerprint_generation.log`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_boot_determinism.log`
- Fingerprints:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/index.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`
- Boot:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`

