# Phase 2 Reliability Semantics (Run/Step/Action)

## Goals
- Idempotent handling for duplicate or replayed events under at-least-once delivery.
- Bounded retry behavior with capped exponential backoff + jitter.
- Dependency isolation via circuit-breaker and bulkhead pools.
- Operational fallback through DLQ + quarantine + replay.
- Backpressure and rate limiting to avoid worker collapse.

## Scope
- `src/aria/adapters/kafka/consumer.py`
- `src/aria/core/reliability/idempotency.py`
- `src/aria/core/reliability/retry_policy.py`
- `src/aria/core/reliability/circuit_bulkhead.py`
- `src/aria/core/reliability/backpressure.py`
- `config/retry_policy.yml`
- `config/rate_limits.yml`

## Idempotency Model
- Key derivation is deterministic and stable across retries:
  - `run_id + step_id + action_id + purpose + tenant_context` hashed into `idmp:<sha256>`.
- Persisted states in Redis/in-memory fallback:
  - `IN_PROGRESS`, `COMPLETE`, `EXPIRED`.
- Worker behavior:
  - `reserve` before executing handler.
  - duplicate `COMPLETE` => cached/no-op path.
  - stale `IN_PROGRESS` => convert to `EXPIRED`, reacquire, continue safely.
  - terminal success => `COMPLETE`.
  - terminal non-retryable failure => `EXPIRED`.

## Retry Policy
- Source: `config/retry_policy.yml`.
- Retry engine classifies failures:
  - transient: timeout/network/rate-limit style failures.
  - permanent: validation/schema/forbidden/unsupported style failures.
- Decision guards:
  - max attempts
  - max total retry window
  - per-run retry budget
- Delay algorithm:
  - capped exponential backoff + jitter.

## Circuit Breaker + Bulkheads
- Bulkhead pools:
  - `browser_automation`
  - `os_automation`
  - `network_api`
  - `llm`
  - `vision_ocr`
  - `default`
- Circuit key = dependency name/capability id.
- Open circuit => fail-fast (`CircuitOpenError`).
- Saturated queue => fail-fast (`BulkheadRejectedError`).

## Backpressure + Rate Limiting
- Source: `config/rate_limits.yml`.
- Token bucket limiter keyed by pool/host.
- In-flight controller:
  - bounded `max_inflight`
  - pause consumer when threshold reached
  - resume after relief threshold.

## Operational Notes
- No V1 capability removed.
- Phase0 governance gates remain required and must stay green.
- Replay tooling is explicit-confirmation only (`scripts/replay_cli.py --confirm`).


## Phase 2.5 Hardening Addendum (Updated)
- Added adapter-side effect ledger for irreversible actions (`src/aria/core/reliability/effect_ledger.py`).
- Enforced envelope identifiers (`operation_id`, `action_id`, `idempotency_key`) at model+contract+schema layers.
- Added reliability release gates and evidence manifest generation for CI.
- Added explicit OpenTelemetry semantic-convention stability control:
  - env: `OTEL_SEMCONV_STABILITY_OPT_IN`
  - supported values: `messaging`, `messaging/dup`, or empty (disable messaging semconv attrs).
  - default: `messaging`.
- Added span-linking from per-message creation context in Kafka consume/subscribe/process spans for stronger forensic traceability in replay/batch flows.
