# Coordination Audit

## What was inspected
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/reasoner.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/routing/router.py`
- `src/aria/routing/records.py`
- Existing tests around graph/planner/executor routing and resilience.

## Observed behavior (facts)
- Execution used planner/reasoner/executor loops, but there was no explicit single final-action decider object.
- ETAC routing decisions were computed, but selection rationale was not consistently persisted to action metadata.
- Loop protection existed indirectly (timeouts/retries), but no explicit repeated-state/repeated-tool signature hard stop.
- Planner parse fallback could degrade to broad generic action; invalid planner output was not explicitly escalated as low-confidence.

## Risks found
- Determinism risk when planner intent and router suggestion diverge.
- Infinite/redundant iteration risk from repeated state or repeated tool signature.
- Weak-planner output could continue without explicit clarification path.

## Fixes implemented
- Added `src/aria/core/brain/coordination.py`:
  - `FinalDecider` with deterministic priority policy: Safety > User Intent > Cost > Speed.
  - Structured rationale/rejections/conflict capture.
  - `LoopGuard` + `LoopBudget` for hard limits and loop signature detection.
  - `apply_guardrail_failure(...)` to force terminal failure (`loop_detected` / `budget_exhausted`).
- Integrated guardrails in `src/aria/core/brain/graph.py`:
  - Runtime loop/budget enforcement during graph stream processing.
  - Emission of structured AGENT_ERROR context when guardrails fire.
- Integrated final decision stage in `src/aria/core/brain/nodes/executor.py`:
  - Planner + router proposals pass through one FinalDecider stage.
  - Decision rationale persisted in execution metadata.
  - ETAC decision records persisted via record store.
- Hardened planner fallback in `src/aria/core/brain/nodes/planner.py`:
  - Detects low-confidence parse fallback.
  - Fails safely in automation mode (`planner_low_confidence`) or requests HITL clarification.

## Tests added
- `tests/unit/core/brain/test_coordination_guardrails.py`
  - Deterministic conflict resolution test.
  - Repeated-state loop detection test.
  - Invalid planner output safe fallback tests (HITL / automation fail-fast).

Run:
- `PYTHONPATH=src ./.venv/Scripts/python.exe -m pytest -q tests/unit/core/brain/test_coordination_guardrails.py`

## Remaining gaps / next steps
- FinalDecider currently resolves planner vs router conflicts; future work can include richer multi-proposal scoring from more agents.
- Existing repo-wide lint policy is stricter than current legacy baseline; targeted validation is passing, full lint cleanup remains separate.
