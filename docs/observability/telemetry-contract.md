# Telemetry Contract (Phase 8)

## Purpose
This contract standardizes trace/metric/log correlation across ARIA runtime paths:
- API -> Brain/Hand/Eye
- Kafka produce/consume
- Redis/HITL state transitions
- Teacher/Judge loop
- Tool adapters and sandbox boundaries

It is designed for actionable observability under load, with low-cardinality labels and no raw PII/secrets.

## Correlation Model
Required identifiers for all actionable telemetry events/logs:
- `trace_id`
- `span_id` (where tracing exists)
- `run_id`
- `step_id`
- `event_id`
- `component`
- `error_type` (if error)

Optional when available:
- `action_id`
- `operation_id`
- `call_id`
- `consumer_group`
- `topic`

## Trace Propagation
- W3C trace context is authoritative (`traceparent`, optional `tracestate`, controlled `baggage`).
- Kafka boundary propagation is implemented via envelope/header contract:
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/adapters/kafka/event_bus.py`
  - `src/aria/adapters/kafka/consumer.py`
- Invalid traceparent handling follows strict sanitization policy:
  - drop untrusted `tracestate`
  - clear baggage at configured untrusted boundaries
  - reference: `src/aria/core/events/trace_context.py`, `src/aria/core/events/baggage_policy.py`

## Metric Naming and Attributes
Use stable, low-cardinality labels.

### Service and Reliability Metrics
- `aria_reliability_duplicate_dedup_hits_total{operation}`
- `aria_reliability_dlq_rate_total{failure_class,reason_code}`
- `aria_reliability_retry_stream_routed_total{tier,route,reason}`
- `aria_reliability_breaker_state_changes_total{dependency,from_state,to_state}`
- `aria_reliability_breaker_open_duration_seconds{dependency}`
- `aria_reliability_bulkhead_queue_depth{pool}`
- `aria_reliability_ordered_retry_barrier_events_total{action}`
- `aria_reliability_quarantine_events_total{reason_code,state}`

### GenAI / Teacher-Judge Aligned Metrics
Semantic mapping:
- OTel `gen_ai.client.operation.duration` -> `aria_gen_ai_client_operation_duration_seconds{provider,model,operation,component}`
- OTel token usage dimensions -> `aria_gen_ai_client_token_usage_total{provider,model,token_type,component}`

Teacher/Judge runtime counters:
- `aria_teacher_judge_calls_total{role,outcome,mode}`
- `aria_teacher_judge_cost_usd_total{role,provider,model}`

## Logging Contract
Required fields for operational logs:
- `trace_id`, `run_id`, `step_id`, `event_id`
- `component`, `severity`
- `error_type` for failures
- `quarantine_reason` for quarantine/replay paths

No raw PII/secrets in logs/events:
- enforced by existing redaction/security gates from Phase 4/5
- verified via CI checks

## Exemplar Guidance
When exemplars are enabled by backend configuration:
- attach exemplars on latency and error histograms/counters where practical
- ensure traces linked by exemplars are retained by sampling policy

## CI Validation
- `scripts/ci/check_telemetry_contract.py`
- `scripts/ci/check_phase8_ops_gates.py`

These checks validate required files, telemetry names, alert/runbook linkage, and SLO/soak readiness.
