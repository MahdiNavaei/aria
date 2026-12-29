from __future__ import annotations

import pytest

from aria.core.teacher_judge.kafka_contracts import (
    KafkaTopicMap,
    TeacherJudgeKafkaProducer,
    deterministic_error_hash,
    event_key_for,
    is_schema_compatible,
)


def test_error_hash_deterministic_for_semantically_equal_payloads() -> None:
    left = {"code": "TIMEOUT", "message": "Request failed"}
    right = {"error_code": "timeout", "error": "request failed"}
    assert deterministic_error_hash(left) == deterministic_error_hash(right)


def test_event_key_uses_required_formula_parts() -> None:
    key = event_key_for(
        user_id_hash="user_1",
        run_id="run_1",
        step_id="step_1",
        error_payload={"code": "timeout"},
    )
    assert key.startswith("user_1:run_1:step_1:")
    assert len(key.split(":")[3]) >= 8


@pytest.mark.asyncio
async def test_idempotent_producer_drops_duplicates() -> None:
    published: list[tuple[str, str]] = []

    async def _publish(topic: str, _message: dict[str, object], event_key: str) -> None:
        published.append((topic, event_key))

    producer = TeacherJudgeKafkaProducer(publish_fn=_publish, schema_version="1.0")
    message = {
        "schema_version": "1.0",
        "user_id_hash": "u1",
        "run_id": "r1",
        "step_id": "s1",
    }
    payload = {"code": "permission_denied"}

    first = await producer.produce(
        topic=KafkaTopicMap.TEACHER_REQUESTS,
        message=dict(message),
        error_payload=payload,
    )
    second = await producer.produce(
        topic=KafkaTopicMap.TEACHER_REQUESTS,
        message=dict(message),
        error_payload=payload,
    )

    assert first is True
    assert second is False
    assert len(published) == 1


@pytest.mark.asyncio
async def test_producer_rejects_incompatible_schema_version() -> None:
    producer = TeacherJudgeKafkaProducer(schema_version="1.0")
    with pytest.raises(ValueError, match="Incompatible schema_version"):
        await producer.produce(
            topic=KafkaTopicMap.JUDGE_REQUESTS,
            message={
                "schema_version": "2.0",
                "user_id_hash": "u1",
                "run_id": "r1",
                "step_id": "s1",
            },
            error_payload={"code": "x"},
        )


@pytest.mark.asyncio
async def test_producer_rejects_unknown_topic() -> None:
    producer = TeacherJudgeKafkaProducer(schema_version="1.0")
    with pytest.raises(ValueError, match="Unknown topic"):
        await producer.produce(
            topic="aria.unknown.topic",
            message={
                "schema_version": "1.0",
                "user_id_hash": "u1",
                "run_id": "r1",
                "step_id": "s1",
            },
            error_payload={"code": "x"},
        )


def test_schema_compatibility_uses_major_version() -> None:
    assert is_schema_compatible("1.0", "1.7") is True
    assert is_schema_compatible("1.0", "2.0") is False
