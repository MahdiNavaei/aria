# Phase 03 - Section 9: Regression & Determinism Test Suite

Generated: 2026-02-20

## Executed Suites
1. WS/Event baseline suite
- File: `Docs/Persian/QA/report/phase-03-test-run-baseline.txt`
- Result: 26 passed

2. WS/Event post-fix suite
- File: `Docs/Persian/QA/report/phase-03-test-run-fix-1.txt`
- Result: 28 passed

3. Regression suite from prior phases
- File: `Docs/Persian/QA/report/phase-03-regression-phase01-02.txt`
- Result: 68 passed

## Added/Updated Tests in Phase-03
- `tests/integration/test_websocket.py::test_websocket_event_messages_include_event_identity`
- `tests/integration/test_websocket.py::test_websocket_maps_hitl_expired_event`
- `tests/unit/core/brain/test_graph_resilience.py` (ordering + one-shot terminal checks)
- `tests/unit/hitl/test_timeout_worker.py` (expiry-before-terminal ordering)

## Determinism and Replay Probes
- `Docs/Persian/QA/report/phase-03-reconnect-probe.json` (15/15 pass)
- `Docs/Persian/QA/report/phase-03-chaos-probe.json` (15/15 successful recoveries)
- `Docs/Persian/QA/report/phase-03-backpressure-probe.json` (20/20 terminal, no stuck)

## Verdict
All required Phase-03 suites and probes pass with deterministic outcomes in verified scope.
