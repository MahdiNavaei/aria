# Phase 02 - Section 10: Critical Issue Resolution

Generated: 2026-02-20

## Fix 1 - Deterministic Graph Integration Test Harness
- Root cause: `test_brain_graph_runs` depended on live infra/event bus paths, causing non-deterministic failure in isolated environments.
- Patch:
  - Updated `tests/integration/test_brain_graph.py` to monkeypatch infra preflight, state-store requirement type, and event emit side-effects.
- Before: `test_brain_graph_runs` failed in baseline.
- After: test is stable and included in final pass.

## Fix 2 - HITL Timeout Persistence + Explicit Expiry Emit
- Root cause: timeout branch in `HITLNode` returned failed state without persisting expired status/removing pending index; no explicit expiry emit.
- Patch (`src/aria/core/brain/nodes/hitl.py`):
  - persist `status=expired`, `expired_at`
  - remove pending set entry
  - emit `EventType.HITL_EXPIRED`
- Before risk: ghost pending sessions and potential duplicate terminal signaling.
- After: timeout path is explicit and clean.

## Fix 3 - Block Late HITL Responses After Expiry
- Root cause: `submit_hitl_response()` accepted responses regardless of current HITL status.
- Patch (`src/aria/core/brain/nodes/hitl.py`):
  - only accept response if `status == pending`
  - ignore non-pending responses with structured log.
- Before risk: timeout could be bypassed by late approval/reject.
- After: expiry is terminal for HITL decision channel.

## Fix 4 - Ensure Terminal `SESSION_ENDED` on Failure Paths
- Root cause: early failure paths in `Brain.run` could bypass terminal lifecycle emit.
- Patch (`src/aria/core/brain/graph.py`):
  - replaced early returns with `preflight_failure` convergence into terminal emit path.
  - added guarded fallback terminal emit for timeout/exception paths (`session_ended_emitted` guard).
- Before risk: missing terminal event on some failure paths.
- After: terminal lifecycle emit coverage is complete in verified scope.

## Diff Justification
- All changes are minimal and root-cause targeted.
- No state-machine redesign.
- No event-name mutation.
- No payload contract weakening.
- No test disabling.

## Performance / Stability Guardrail
- Phase-02 suite runtime remained stable (`~40s`, 30 tests).
- Phase-01 regression re-run remained stable (`~14s`, 66 tests).
- Determinism probe: 15/15 passes, failed_runs=0.
- WS cleanup probe: zero residual active/subscription/pong/event entries after 30 connect/disconnect cycles.

## Evidence Files
- `Docs/Persian/QA/report/phase-02-test-run-baseline.txt`
- `Docs/Persian/QA/report/phase-02-test-run-final.txt`
- `Docs/Persian/QA/report/phase-02-regression-phase01.txt`
- `Docs/Persian/QA/report/phase-02-determinism-probe.json`
- `Docs/Persian/QA/report/phase-02-ws-leak-probe.json`
- `Docs/Persian/QA/report/phase-02-concurrency-probe.json`
