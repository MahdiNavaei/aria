# PHASE2_RELIABILITY_SEMANTICS_RUN_STEP_ACTION_REPORT

## 1) Summary of Design Decisions (with tradeoffs)

### Decision A: Reliability logic is centralized in Kafka worker path
- Implemented in `src/aria/adapters/kafka/consumer.py`.
- Why: run/step/action reliability must be enforced where duplicate delivery and retry occur.
- Tradeoff: consumer complexity increased, but reliability guarantees became explicit and testable.

### Decision B: Deterministic idempotency keying with tenant-aware hash
- Implemented in `src/aria/core/reliability/idempotency.py`.
- Why: at-least-once delivery and replay require stable keys across retries/restarts.
- Tradeoff: strict key material standardization is required for producers; inconsistent payload identifiers reduce dedupe efficiency.

### Decision C: Retry policy is config-driven and bounded
- Implemented with `config/retry_policy.yml` + `src/aria/core/reliability/retry_policy.py`.
- Why: retry storms must be prevented while preserving transient recovery.
- Tradeoff: some borderline errors are treated as permanent until classifier rules are expanded.

### Decision D: Circuit-breaker + bulkhead wrappers are fail-fast
- Implemented in `src/aria/core/reliability/circuit_bulkhead.py`.
- Why: avoid cascading failures and protect worker throughput.
- Tradeoff: fail-fast increases DLQ volume during outages, by design.

### Decision E: Existing `dlq.v1` retained as unified dead-letter stream
- Implemented in `src/aria/core/reliability/dlq_router.py` and consumer integration.
- Why: avoid contract churn while adding richer failure metadata.
- Tradeoff: no new topic namespace was introduced; routing remains unified rather than per-topic DLQ fanout.

## 2) Exact List of Files Changed/Added

### Added
- `src/aria/core/reliability/__init__.py`
- `src/aria/core/reliability/idempotency.py`
- `src/aria/core/reliability/retry_policy.py`
- `src/aria/core/reliability/circuit_bulkhead.py`
- `src/aria/core/reliability/backpressure.py`
- `src/aria/core/reliability/dlq_router.py`
- `config/retry_policy.yml`
- `config/rate_limits.yml`
- `scripts/replay_cli.py`
- `tests/unit/core/reliability/test_retry_policy.py`
- `tests/unit/core/reliability/test_backpressure.py`
- `tests/unit/core/reliability/test_circuit_bulkhead.py`
- `tests/unit/core/reliability/test_idempotency.py`
- `tests/unit/core/reliability/test_dlq_router.py`
- `tests/unit/scripts/test_replay_cli.py`
- `tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py`
- `tests/integration/test_slice_dlq_replay_no_double_effect.py`
- `tests/integration/test_slice_backpressure_pause_resume.py`
- `Docs/phase-02-reliability-semantics.md`
- `Docs/phase-02-dlq-and-replay.md`

### Modified
- `src/aria/adapters/kafka/consumer.py`
- `src/aria/core/reliability/idempotency.py` (stale IN_PROGRESS reacquire refinement)
- `AGENTS.md` (execution ledger updates)

## 3) New/Changed Kafka Topics and Schema Versions

- Topic changes: **none**
- Schema version changes: **none**
- Ownership artifacts: **unchanged** (`contracts/kafka/topics.yml` remained valid)
- Validation evidence:
  - `python scripts/schema_check.py --repo-root .` => pass
  - `python scripts/ci/check_topic_ownership.py --repo-root .` => pass

## 4) Idempotency Model (keys, records, TTLs, transitions)

### Key format
- Function: `build_idempotency_key(...)` in `src/aria/core/reliability/idempotency.py`
- Input material:
  - `run_id`
  - `step_id`
  - `action_id`
  - `purpose` (`run.start`, `run.step.start`, `run.step.end`, `action_request`, `action_result`)
  - `tenant_context`
  - static server-side namespace salt (`aria.phase2.idempotency.v1`)
- Output: `idmp:<sha256>`

### Event mapping
- `session.started` -> `run.start`
- `brain.step.started` -> `run.step.start`
- `brain.step.completed` -> `run.step.end`
- `hand.execution.started` -> `action_request`
- `hand.execution.completed`/`hand.execution.failed` -> `action_result`

### Store record states
- `IN_PROGRESS`
- `COMPLETE`
- `EXPIRED`

### Transition semantics
- Reserve path:
  - `reserve_for_event` -> `reserve` -> `idempotency_set_if_absent` or stale recovery CAS.
- Success path:
  - `complete` uses CAS `expected_owner + expected_state=IN_PROGRESS`.
- Terminal failure path:
  - `expire` uses CAS `expected_owner + expected_state=IN_PROGRESS`.
- Crash/restart handling:
  - stale `IN_PROGRESS` beyond lease is converted to `EXPIRED` then reacquired.

### TTL discipline
- Idempotency TTL default: 3600s (configurable via coordinator constructor).
- IN_PROGRESS lease guard default: 120s.

## 5) Retry Policy (classification, algorithm, limits)

### Config source
- `config/retry_policy.yml`

### Error classification
- Transient:
  - timeout/network/rate-limit patterns
  - transient exception type names (`TimeoutError`, `ConnectionError`, `OSError`, `RedisError`, `KafkaError`, `CircuitOpenError`, `BulkheadRejectedError`)
- Permanent:
  - validation/schema/authz/forbidden/malformed/unsupported patterns

### Algorithm
- Capped exponential backoff:
  - `delay = min(max_delay, base_delay * 2^(attempt-1))`
- Jitter:
  - multiplicative jitter ratio from policy.

### Hard stop conditions per operation
- `max_attempts`
- `max_total_seconds`
- `retry_budget_per_run`

## 6) Circuit Breaker and Bulkhead Config

### Circuit behavior
- Uses existing breaker registry (`aria.core.resilience.circuit_breaker`) via `DependencyResilienceGuard`.
- Open breaker => `CircuitOpenError` fail-fast.

### Bulkhead pools
- `browser_automation`: concurrency 3, queue 6
- `os_automation`: concurrency 2, queue 4
- `network_api`: concurrency 6, queue 12
- `llm`: concurrency 4, queue 8
- `vision_ocr`: concurrency 3, queue 6
- `default`: concurrency 4, queue 8

### Saturation behavior
- If queue bound is exceeded => `BulkheadRejectedError` and worker uses retry/DLQ policy.

## 7) DLQ/Quarantine + Replay Procedure

### DLQ routing
- Worker path: `EventConsumer._send_to_dlq` in `src/aria/adapters/kafka/consumer.py`
- Builder: `build_dlq_event` in `src/aria/core/reliability/dlq_router.py`
- Includes:
  - original envelope
  - classification + error summary/fingerprint
  - retry history
  - handler version

### Quarantine model
- Manager: `RunQuarantineManager` in `src/aria/core/reliability/dlq_router.py`
- Storage key: `reliability:quarantine:<run_id>`
- Behavior:
  - repeated failures increment counter
  - run is quarantined when threshold reached
  - success clears quarantine state

### Replay tooling
- CLI: `scripts/replay_cli.py`
- Safety gate:
  - mandatory `--confirm`
- Modes:
  - replay DLQ envelope: `--dlq-event-file <file> --target-topic <topic> --confirm`
  - replay trace run: `--trace-id <id> --confirm`

## 8) Backpressure + Rate Limiting

### Rate limiting
- Source: `config/rate_limits.yml`
- Implementation: `TokenBucketLimiter` in `src/aria/core/reliability/backpressure.py`
- Key strategy: `pool[:host]` (example: `network_api:api.example.com`)

### Backpressure
- Worker in-flight cap with pause/resume:
  - pause when in-flight reaches threshold
  - resume when below relief threshold
- Implementation:
  - `InflightBackpressure` and consumer run loop in `src/aria/adapters/kafka/consumer.py`

## 9) Tests Added (unit/integration/slice) and Commands

### Unit tests
- `tests/unit/core/reliability/test_retry_policy.py`
- `tests/unit/core/reliability/test_backpressure.py`
- `tests/unit/core/reliability/test_circuit_bulkhead.py`
- `tests/unit/core/reliability/test_idempotency.py`
- `tests/unit/core/reliability/test_dlq_router.py`
- `tests/unit/scripts/test_replay_cli.py`

### Integration/slice tests
- `tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py`
- `tests/integration/test_slice_dlq_replay_no_double_effect.py`
- `tests/integration/test_slice_backpressure_pause_resume.py`

### Commands executed
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest tests/unit/core/reliability -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py tests/integration/test_slice_dlq_replay_no_double_effect.py tests/integration/test_slice_backpressure_pause_resume.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_kafka_event_bus.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_event_bus.py tests/integration/test_event_emitter.py tests/integration/test_kafka_envelope_roundtrip.py tests/integration/test_kafka_invalid_envelope_rejected.py tests/integration/test_kafka_trace_context_policy.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/scripts/test_replay_cli.py -q

.\.venv\Scripts\python.exe scripts/schema_check.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_topic_ownership.py --repo-root .
.\.venv\Scripts\python.exe scripts/capability_smoke_check.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_capability_presence.py --repo-root .
```

## 10) Observed Test Results (summaries)

- `tests/unit/core/reliability`: **12 passed**
- Phase2 slice integration trio: **3 passed**
- `tests/unit/adapters/test_kafka_event_bus.py`: **6 passed**
- Kafka/event integration regression subset: **9 passed**
- `tests/unit/scripts/test_replay_cli.py`: **1 passed**
- Phase0 governance scripts: **all pass**

## 11) Risks + Follow-ups (Phase 3 / Phase 4)

1. Consumer-level reliability now enforces strong semantics, but producer-side operation keys for all event producers are not yet uniformly standardized by explicit schema fields (`operation_id`, `action_id`).
2. `dlq.v1` remains unified; per-topic DLQ fanout (`aria.dlq.<topic>`) can improve triage in larger deployments.
3. Replay CLI currently replays from file payload and trace id. Phase 3 can add direct Kafka DLQ fetch by key/offset with signed operator audit trail.
4. Bulkhead config is static defaults. Phase 3 should expose full config via settings with runtime telemetry dashboards.
5. Quarantine threshold is global per run. Phase 4 can add per-event-type thresholds and policy-driven release workflows.

## Phase0 Compatibility Statement

- No V1 capability removed or disabled.
- Phase0 release-gate scripts remained green after Phase2 changes.

