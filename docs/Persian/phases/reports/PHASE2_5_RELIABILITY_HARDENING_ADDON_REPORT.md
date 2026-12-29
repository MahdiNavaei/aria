# PHASE2_5_RELIABILITY_HARDENING_ADDON_REPORT

## 1) What Changed Beyond Phase2 (and Why)
### Scope
Phase 2.5 focused on production-under-load hardening on top of Phase 2 reliability semantics:
- adapter-side side-effect idempotency (not only Kafka consumer dedupe)
- deterministic envelope identifiers (`operation_id`, `action_id`, `idempotency_key`)
- DLQ triage metadata + fingerprinting + CLI summarization
- replay safety modes (`dry-run`, `shadow`, `apply --confirm`) with irreversible guards
- load/chaos guardrails (retry budget enforcement, circuit/bulkhead/backpressure signals)
- OTel messaging + reliability metrics standardization
- CI release gates + evidence manifest

### Key Added/Updated Files
- `src/aria/core/reliability/effect_ledger.py`
- `src/aria/core/reliability/metrics.py`
- `src/aria/core/reliability/otel_messaging.py`
- `src/aria/core/reliability/idempotency.py`
- `src/aria/adapters/kafka/consumer.py`
- `src/aria/adapters/kafka/event_bus.py`
- `src/aria/core/hand/executor.py`
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/core/events/validator.py`
- `contracts/event_envelope/v1/event_envelope.schema.json`
- `scripts/replay_cli.py`
- `scripts/dlq_stats.py`
- `scripts/ci/check_phase2_5_reliability_gates.py`
- `scripts/generate_reliability_evidence_manifest.py`
- `.github/workflows/phase2_5_reliability_gates.yml`

### Tradeoffs
- Conservative default for irreversible replay: blocked unless explicit `--allow-irreversible` and `--confirm`.
- Consumer retry flow changed to fail-safe when retry decision says retry but max-attempt cap already reached (prevents silent drop).
- Added low-cost metrics and static gates; no destructive runtime behavior was introduced.

## 2) Side-Effect Idempotency Design (Adapter Ledger + Fingerprint + TTL)
### Design
- `ActionSafetyClass` introduced:
  - `SAFE_READ`
  - `SAFE_WRITE_REVERSIBLE`
  - `IRREVERSIBLE_WRITE`
- `EffectLedger.prepare()` enforces adapter-side dedupe keyed by `(tenant_id, idempotency_key)`.
- `compute_effect_fingerprint()` deterministic hash input:
  - `adapter_id`, `action_type`, `target_resource_id`, `normalized_payload_digest`, version salt.
- `EffectLedger.finalize()` marks state `APPLIED` with observed fingerprint + result digest.
- `HandExecutor` integration:
  - blocks missing idempotency on irreversible paths
  - returns `already_applied` for duplicate irreversible calls
  - records planned and observed effect fingerprints in result/evidence.

### Evidence
- Code:
  - `src/aria/core/reliability/effect_ledger.py`
  - `src/aria/core/hand/executor.py`
- Tests:
  - `tests/unit/core/reliability/test_effect_ledger.py`
  - `tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py`

## 3) Envelope Enforcement (`operation_id` / `action_id` / `idempotency_key`)
### Enforcement
- Added envelope fields at model + schema + validator layer:
  - `operation_id`
  - `action_id`
  - `idempotency_key`
- `envelope_contract.normalize_envelope_identifiers()` derives missing IDs deterministically where possible.
- strict validation rejects missing required fields in strict mode.
- consumer and producer both validate envelope paths.

### Evidence
- Code:
  - `src/aria/models/events/envelope.py`
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/core/events/validator.py`
  - `contracts/event_envelope/v1/event_envelope.schema.json`
- Tests:
  - `tests/unit/events/test_envelope_operation_id_enforcement.py`
  - `tests/unit/events/test_envelope_contract.py`

## 4) DLQ Triage Design (Reason Codes + Fingerprints)
### Additions
- `build_dlq_event()` now emits structured triage metadata:
  - `failure_class`
  - `reason_code`
  - `error_fingerprint`
  - `handler_version`, `build_id`, `consumer_group`, `partition`, `offset`
- `EventConsumer` maps runtime errors to low-cardinality reason/failure classes.
- `scripts/dlq_stats.py` aggregates DLQ payloads by fingerprint/reason/failure class.

### Evidence
- Code:
  - `src/aria/core/reliability/dlq_router.py`
  - `src/aria/adapters/kafka/consumer.py`
  - `scripts/dlq_stats.py`
- Tests:
  - `tests/unit/core/reliability/test_dlq_router.py`
  - `tests/unit/scripts/test_dlq_stats.py`
  - `tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py`

### Sample `dlq_stats` Output
From `outputs/master_pipeline_evidence/phase2_5_samples/dlq_stats_sample.json`:
```json
{
  "pass": true,
  "records": 3,
  "groups": 2,
  "top": [
    {"fingerprint": "fp-same", "reason_code": "timeout", "failure_class": "TIMEOUT", "count": 2},
    {"fingerprint": "fp-other", "reason_code": "invalid_envelope", "failure_class": "VALIDATION", "count": 1}
  ]
}
```

## 5) Replay Safety Modes + Guardrails
### Implemented Modes
- `--dry-run`:
  - validates strict envelope
  - inspects effect ledger
  - no external side-effect execution
- `--shadow`:
  - logic path only; returns simulated replay result
- `--apply --confirm`:
  - requires explicit confirmation
  - blocks irreversible replay unless `--allow-irreversible`

### Guardrails
- max-events bound
- per-tenant rate limit
- replay metadata annotation (`replay`, `replay_mode`, `replay_batch_id`)
- preserves original `operation_id/action_id/idempotency_key`

### Evidence
- Code:
  - `scripts/replay_cli.py`
- Tests:
  - `tests/unit/scripts/test_replay_cli.py`
  - `tests/unit/scripts/test_replay_cli_modes.py`
  - `tests/integration/test_replay_dry_run_then_apply_no_double_effect.py`

### Sample Dry-Run Artifact
- `outputs/master_pipeline_evidence/phase2_5_samples/replay_dry_run_sample.json`

## 6) Load/Chaos Findings + Limits
### Hardening
- Consumer-level backpressure controls:
  - max in-flight cap
  - pause/resume under pressure
- Retry budget enforcement from `RetryPolicyEngine`.
- Circuit-breaker + bulkhead integration via `DependencyResilienceGuard`.
- Fail-safe fix: if retry decision says retry on terminal attempt, now coerced to terminal failure path (DLQ/quarantine), not silent exit.

### Evidence
- Code:
  - `src/aria/adapters/kafka/consumer.py`
  - `src/aria/core/reliability/retry_policy.py`
  - `src/aria/core/reliability/circuit_bulkhead.py`
- Tests:
  - `tests/unit/core/reliability/test_retry_policy.py`
  - `tests/unit/core/reliability/test_retry_budget_and_quarantine.py`
  - `tests/integration/test_slice_backpressure_pause_resume.py`
  - `tests/integration/test_reliability_chaos_lite_tool_adapter.py`

## 7) Observability Standardization (Spans + Metrics + Logs)
### Spans
- Kafka send/receive/process spans with messaging semantic attrs via:
  - `src/aria/core/reliability/otel_messaging.py`
  - used in producer/consumer paths.
- Semantic-convention stability control added:
  - env: `OTEL_SEMCONV_STABILITY_OPT_IN`
  - values: `messaging` (default), `messaging/dup`, or empty to disable messaging attrs.
- Per-message span links added for consume/subscribe/process paths (creation context linked explicitly).

### Metrics
- `duplicate_dedup_hits`
- `idempotency_inprogress_age_seconds`
- `dlq_rate_total`
- `replay_rate_total`
- `breaker_open_total`
- `breaker_open_seconds`
- `bulkhead_queue_depth`
- `pause_resume_events_total`

### Evidence
- Code:
  - `src/aria/core/reliability/metrics.py`
  - `src/aria/adapters/kafka/consumer.py`
  - `src/aria/adapters/kafka/event_bus.py`
- Tests:
  - `tests/integration/test_kafka_trace_context_policy.py`

## 8) CI/Release Gates and Evidence Manifest
### Gates
- Added workflow:
  - `.github/workflows/phase2_5_reliability_gates.yml`
- Jobs:
  - `phase2.5/reliability_contract_gates`
  - `phase2.5/reliability_test_slice`
  - `phase2.5/reliability_evidence_manifest_gate`

### Static Reliability Gate Script
- `scripts/ci/check_phase2_5_reliability_gates.py`
  - checks irreversible idempotency propagation in hand executor
  - checks envelope ID enforcement
  - checks DLQ reason/fingerprint fields

### Evidence Manifest
- Generated:
  - `outputs/master_pipeline_evidence/reliability_manifest.json`
- Includes test inventory + missing test detection + sample output pointers.

## 9) Commands Run + Observed Results
### Unit Suite (Phase2.5)
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest tests/unit/core/reliability/test_effect_ledger.py tests/unit/core/reliability/test_idempotency.py tests/unit/core/reliability/test_retry_policy.py tests/unit/core/reliability/test_circuit_bulkhead.py tests/unit/core/reliability/test_backpressure.py tests/unit/core/reliability/test_dlq_router.py tests/unit/core/reliability/test_otel_messaging.py tests/unit/core/reliability/test_retry_budget_and_quarantine.py tests/unit/events/test_envelope_operation_id_enforcement.py tests/unit/events/test_envelope_contract.py tests/unit/scripts/test_replay_cli.py tests/unit/scripts/test_replay_cli_modes.py tests/unit/scripts/test_dlq_stats.py tests/unit/scripts/test_phase2_5_reliability_gates.py tests/unit/scripts/test_generate_reliability_evidence_manifest.py -q
```
Observed: `34 passed`.

### Integration + Chaos-Lite
```powershell
$env:PYTHONPATH='src'
.\\.venv\\Scripts\\python.exe -m pytest tests/integration/test_slice_brain_kafka_worker_redis_idempotent.py tests/integration/test_slice_dlq_replay_no_double_effect.py tests/integration/test_slice_backpressure_pause_resume.py tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py tests/integration/test_replay_dry_run_then_apply_no_double_effect.py tests/integration/test_kafka_trace_context_policy.py tests/integration/test_reliability_chaos_lite_tool_adapter.py tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py tests/integration/test_hitl_timeout_chaos.py -q
```
Observed: `11 passed`.

### Governance/Parity Gates
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts\schema_check.py --repo-root .
.\.venv\Scripts\python.exe scripts\ci\check_topic_ownership.py --repo-root .
.\.venv\Scripts\python.exe scripts\capability_smoke_check.py --repo-root .
.\.venv\Scripts\python.exe scripts\ci\check_capability_presence.py --repo-root .
.\.venv\Scripts\python.exe scripts\ci\check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence
.\.venv\Scripts\python.exe scripts\ci\check_phase2_5_reliability_gates.py --repo-root .
```
Observed: all `pass=true`.

## 10) Acceptance Checklist (Phase 2.5)
- [x] A) Strict side-effect idempotency at adapter boundary
- [x] B) DLQ triage metadata + grouping + tooling
- [x] C) Load/fault graceful degradation (bounded retries, backpressure, breaker/bulkhead)
- [x] D) Observability standardization (messaging spans + required reliability metrics)
- [x] E) CI gates + evidence manifest

## 11) Known Issues / Phase 3 Follow-Ups
1. `breaker_open_seconds` currently reflects configured open window; future improvement can report measured open duration histogram.
2. Replay `apply` path intentionally stays guarded and requires explicit operator confirmation; Teacher/Judge approval hook can be added in Phase 3.
3. Some legacy unrelated test failures outside this scope were previously documented; this phase did not alter those modules.

## 12) A+ Polish Addendum (Requested)
### A) OTel semconv stability opt-in
- Implemented in `src/aria/core/reliability/otel_messaging.py`.
- Explicit env control: `OTEL_SEMCONV_STABILITY_OPT_IN` with default `messaging`.
- `messaging/dup` adds controlled duplicate attrs for migration windows.
- Unit proof: `tests/unit/core/reliability/test_otel_messaging.py`.

### B) Span links per message for batch/replay forensics
- `messaging_span(..., link_contexts=[...])` now supported.
- Consumer and event bus now pass per-message trace link contexts:
  - `src/aria/adapters/kafka/consumer.py`
  - `src/aria/adapters/kafka/event_bus.py`
- Effect: explicit creation-context linkage without relying on implicit parent-child coupling.

### C) DLQ fingerprint includes normalized payload digest
- Implemented in `src/aria/core/reliability/dlq_router.py`.
- Added normalization filter to remove volatile/high-cardinality fields before digesting.
- DLQ payload/metadata now include `payload_digest`.
- Test proof:
  - `tests/unit/core/reliability/test_dlq_router.py::test_dlq_fingerprint_uses_normalized_payload_digest`
  - `tests/integration/test_dlq_poison_pill_routes_and_triage_groups.py`.

### D) Rebalance + duplicate-after-commit-boundary safety
- Added integration test:
  - `tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py`
- Simulates worker rebalance/restart duplicate delivery and validates side-effect executes exactly once via shared idempotency state.
