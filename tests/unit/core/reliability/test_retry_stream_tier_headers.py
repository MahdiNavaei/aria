from __future__ import annotations

from aria.core.reliability.retry_stream import build_retry_headers, retry_is_due, should_emit_tombstone
from aria.core.teacher_judge.kafka_contracts import KafkaHeaderMap, KafkaTopicMap


def test_phase3_retry_headers_preserve_original_timestamp_and_set_attempt() -> None:
    headers = build_retry_headers(
        existing_headers={KafkaHeaderMap.ORIGINAL_EVENT_TS_MS: "1000"},
        retry_tier=2,
        retry_attempt=3,
        order_key="order-1",
    )
    assert headers[KafkaHeaderMap.ORIGINAL_EVENT_TS_MS] == "1000"
    assert headers[KafkaHeaderMap.RETRY_TIER] == "2"
    assert headers[KafkaHeaderMap.RETRY_ATTEMPT] == "3"
    assert headers[KafkaHeaderMap.ORDER_KEY] == "order-1"


def test_phase3_retry_due_check_uses_original_timestamp() -> None:
    headers = {
        KafkaHeaderMap.ORIGINAL_EVENT_TS_MS: "1000",
        KafkaHeaderMap.RETRY_TIER: "2",
    }
    assert retry_is_due(headers, now_ms=20_999) is False
    assert retry_is_due(headers, now_ms=21_001) is True


def test_phase3_tombstone_emitted_only_for_retry_topics() -> None:
    assert should_emit_tombstone(success=True, topic=KafkaTopicMap.RETRY_T1) is True
    assert should_emit_tombstone(success=True, topic="hand.execution.v1") is False
    assert should_emit_tombstone(success=False, topic=KafkaTopicMap.RETRY_T1) is False

