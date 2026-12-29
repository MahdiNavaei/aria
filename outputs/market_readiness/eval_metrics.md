# Eval Metrics

## Implemented
- Agent-OS metrics emitter exists in `src/aria/core/eval/metrics.py`.
- Metrics implemented:
  - `task_success_rate`
  - `time_to_first_success`
  - `intervention_rate`
  - `regret_rate`
  - `why_why_not_helpfulness`
- Emitted events are structured and privacy-aware:
  - user id can be anonymized
  - run/step fields required
  - timestamps included
  - payload passed through privacy-safe redaction
- Idempotent emission is implemented with deterministic key tracking per emitter instance.

## Schemas
- JSON schema for metric envelope:
  - `src/aria/core/events/schemas/agent_os_metric_event.schema.json`
- Runtime event schema with `agent_role` and `event_key`:
  - `src/aria/core/events/schemas/agent_runtime_event.schema.json`

## Tests
- `tests/unit/core/eval/test_metrics.py`
  - required schema fields present
  - idempotent emission for duplicate key
- `tests/unit/adapters/test_kafka_event_bus.py`
  - event-key idempotent publish behavior at bus level
