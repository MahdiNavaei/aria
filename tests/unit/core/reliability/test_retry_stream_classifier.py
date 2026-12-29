from __future__ import annotations

from aria.core.reliability.retry_stream import RetryRoute, classify_retry_route, next_retry_topic
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap


def test_phase3_retry_stream_classifier_routes_transient_by_tier() -> None:
    tier1 = classify_retry_route(failure_class="TRANSIENT_DEP", retry_attempt=1)
    tier2 = classify_retry_route(failure_class="TRANSIENT_DEP", retry_attempt=2)
    tier3 = classify_retry_route(failure_class="TRANSIENT_DEP", retry_attempt=3)
    exhausted = classify_retry_route(failure_class="TRANSIENT_DEP", retry_attempt=4)
    assert (tier1.route, tier1.topic) == (RetryRoute.RETRY, KafkaTopicMap.RETRY_T1)
    assert (tier2.route, tier2.topic) == (RetryRoute.RETRY, KafkaTopicMap.RETRY_T2)
    assert (tier3.route, tier3.topic) == (RetryRoute.RETRY, KafkaTopicMap.RETRY_T3)
    assert exhausted.route == RetryRoute.DLQ


def test_phase3_retry_stream_classifier_sends_unrecoverable_to_dlq() -> None:
    decision = classify_retry_route(failure_class="VALIDATION", retry_attempt=1)
    assert decision.route == RetryRoute.DLQ
    assert decision.reason == "unrecoverable_failure_class"


def test_phase3_next_retry_topic_chain() -> None:
    assert next_retry_topic(None) == KafkaTopicMap.RETRY_T1
    assert next_retry_topic(KafkaTopicMap.RETRY_T1) == KafkaTopicMap.RETRY_T2
    assert next_retry_topic(KafkaTopicMap.RETRY_T2) == KafkaTopicMap.RETRY_T3
    assert next_retry_topic(KafkaTopicMap.RETRY_T3) is None

