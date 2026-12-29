# Kafka Schema and Idempotency

## Event Key
- Deterministic key implemented in `src/aria/core/events/keying.py`:
  - `user_id + run_id + step_id + error_hash`
- Teacher-Judge scoped keying also implemented in `src/aria/core/teacher_judge/kafka_contracts.py` using:
  - `user_id_hash + run_id + step_id + error_hash`

## Idempotent Produce
- Kafka event bus duplicate suppression by `event_key` in:
  - `src/aria/adapters/kafka/event_bus.py`
- Teacher-Judge producer duplicate suppression in:
  - `TeacherJudgeKafkaProducer` (`src/aria/core/teacher_judge/kafka_contracts.py`)

## Schema Versioning
- Schema version fields are enforced in runtime/metric and teacher-judge message envelopes.
- Compatibility guard (major version check) exists in `is_schema_compatible`.

## Agent Role and Privacy
- `agent_role` is part of runtime/metric schema contracts.
- Privacy-safe payload redaction helpers:
  - `src/aria/core/events/keying.py`

## Schema Files
- `src/aria/core/events/schemas/agent_runtime_event.schema.json`
- `src/aria/core/events/schemas/agent_os_metric_event.schema.json`

## Teacher-Judge Topic Map
- `aria.runs.events`
- `aria.teacher.requests`
- `aria.teacher.critiques`
- `aria.judge.requests`
- `aria.judge.verdicts`
- `aria.learning.policy_candidates`
- `aria.learning.policy_patches`
- `aria.learning.memory_notes`
- `aria.learning.eval_cases`
- `aria.learning.rollout_events`

## Tests
- `tests/unit/adapters/test_kafka_event_bus.py`
- `tests/unit/core/eval/test_metrics.py`
- `tests/unit/teacher_judge/test_kafka_contracts.py`
