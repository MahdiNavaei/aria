# Brain Executor Hardening

## Objective
Reduce nondeterminism and replay risk in action execution.

## Changes
- Enforced observe-before-act contract:
  - executor fails fast on non-`brain.*` capability when `current_observation` is missing.
- Hardened idempotency key in execution schema:
  - `trace_id:step_id:attempt:capability:params_hash`
  - file: `src/aria/core/schemas/execution.py`
- Updated tests to use current executor contract (`get_hand_executor` path and required observation).

## Determinism Impact
- Retry attempts are explicitly separated at idempotency key level.
- Parameter changes no longer collide under same trace/step.
- Prevents action execution on stale/no observation context.

## Residual Risk
- Full durable checkpoint-before-side-effect semantics are not fully implemented in Brain layer.
- Side-effect replay safety still depends on downstream capability implementations.

## Validation
- `tests/unit/test_executor.py`
- `tests/unit/core/brain/test_observe_before_act.py`
- `tests/unit/core/brain/test_latency_guardrails.py`
- Result: pass.
