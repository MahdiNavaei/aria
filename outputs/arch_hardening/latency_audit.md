# Latency Audit

## What was inspected
- LLM call sites in planner/reasoner/executor.
- `src/aria/core/llm/cache.py` (existing cache helpers).
- Brain loop/control flow in `src/aria/core/brain/graph.py` and new guardrails.
- Existing safety timeout tests and runtime limits.

## Observed behavior (facts)
- LLM routing existed, but response caching was not consistently applied to planner/reasoner call path.
- Run-level budgets for LLM calls/tokens were not explicitly enforced as terminal guardrails.
- Early-stop conditions were implicit (timeouts/retries), without dedicated stable-signature cutoff.

## Risks found
- Repeated prompts in planning/reasoning could amplify latency.
- Runaway chains could continue until coarse timeout.

## Fixes implemented
- Added scoped response cache: `src/aria/core/llm/response_cache.py`
  - Cache key includes tenant/user + role + messages + key kwargs.
  - Uses state-store cache with short TTL.
  - Avoids cross-tenant cache leakage.
- Integrated cached generation in:
  - `src/aria/core/brain/nodes/planner.py`
  - `src/aria/core/brain/nodes/reasoner.py`
- Added run-level LLM counters in state:
  - `llm_call_count`
  - `llm_tokens_used`
  - defined in `src/aria/core/brain/state.py` and updated by planner/reasoner.
- LoopGuard budget checks now include:
  - `max_llm_calls`
  - `max_total_tokens`
  - repeated-state/tool early-stop (`loop_detected`)
  - budget exhaustion (`budget_exhausted`)

## Tests added
- `tests/unit/core/brain/test_latency_guardrails.py`
  - Cache hit avoids duplicate LLM call.
  - Cache scope isolation by tenant/user.
  - Budget-exhausted on LLM overrun.
  - Early-stop on stable repeated state.

Run:
- `PYTHONPATH=src ./.venv/Scripts/python.exe -m pytest -q tests/unit/core/brain/test_latency_guardrails.py`

## Remaining gaps / next steps
- Broader cache coverage for additional executor-side LLM helpers can be added incrementally.
- If needed, add adaptive pruning thresholds to config (currently deterministic defaults).
