# Phase 04 - Section 7: Decision Logging to Kafka

Generated: 2026-02-20

## Required Decision Events
- Decision creation: `human.action.received`
- Approval/rejection: `human.feedback.received` with action payload
- Expiry: `hitl.expired`
- Terminal: `session.ended`

## Fix Applied
Issue: `hitl.expired` was not explicitly topic-mapped and fell back to error topic.

Patch:
- `src/aria/adapters/kafka/event_bus.py`
- Added explicit mapping: `EventType.HITL_EXPIRED -> HUMAN_ACTION_TOPIC`.

Validation:
- `tests/unit/adapters/test_kafka_event_bus.py::test_get_topic_for_event`
- Existing idempotency proof retained:
  - `tests/unit/adapters/test_kafka_event_bus.py::test_publish_to_topic_is_idempotent_by_event_key`

## Result
- Decision creation logging: PASS
- Approval logging: PASS
- Rejection logging: PASS
- Expiry logging: PASS
- Duplicate suppression (event_key): PASS
- Missing audit trail in verified scope: not observed
