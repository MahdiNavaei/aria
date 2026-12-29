"""Retry stream routing policy and Kafka header mechanics."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from aria.core.config import is_feature_enabled
from aria.core.teacher_judge.kafka_contracts import KafkaHeaderMap, KafkaTopicMap


class RetryRoute(StrEnum):
    """Route output for one failed processing attempt."""

    RETRY = "retry"
    DLQ = "dlq"


@dataclass(frozen=True)
class RetryTier:
    """One retry tier definition."""

    topic: str
    delay_seconds: int


@dataclass(frozen=True)
class RetryRoutingDecision:
    """Routing decision for retry stream."""

    route: RetryRoute
    topic: str
    tier: int
    reason: str


DEFAULT_RETRY_TIERS: tuple[RetryTier, ...] = (
    RetryTier(topic=KafkaTopicMap.RETRY_T1, delay_seconds=5),
    RetryTier(topic=KafkaTopicMap.RETRY_T2, delay_seconds=20),
    RetryTier(topic=KafkaTopicMap.RETRY_T3, delay_seconds=60),
)

UNRECOVERABLE_CLASSES = frozenset({"VALIDATION", "POLICY"})


def classify_retry_route(*, failure_class: str, retry_attempt: int) -> RetryRoutingDecision:
    """Classify failed message into retry tier or DLQ."""
    if is_feature_enabled("PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION"):
        return RetryRoutingDecision(
            route=RetryRoute.DLQ,
            topic="dlq.v1",
            tier=0,
            reason="phase10_retry_escalation_disabled",
        )
    normalized_class = str(failure_class or "").upper()
    if normalized_class in UNRECOVERABLE_CLASSES:
        return RetryRoutingDecision(
            route=RetryRoute.DLQ,
            topic="dlq.v1",
            tier=0,
            reason="unrecoverable_failure_class",
        )
    if retry_attempt <= 1:
        tier = 1
    elif retry_attempt == 2:
        tier = 2
    elif retry_attempt == 3:
        tier = 3
    else:
        return RetryRoutingDecision(
            route=RetryRoute.DLQ,
            topic="dlq.v1",
            tier=0,
            reason="retry_tiers_exhausted",
        )
    retry_tier = DEFAULT_RETRY_TIERS[tier - 1]
    return RetryRoutingDecision(
        route=RetryRoute.RETRY,
        topic=retry_tier.topic,
        tier=tier,
        reason="transient_retry_route",
    )


def next_retry_topic(current_topic: str | None) -> str | None:
    """Return next retry topic from current topic or None when exhausted."""
    normalized = str(current_topic or "").strip()
    if not normalized:
        return DEFAULT_RETRY_TIERS[0].topic
    for index, tier in enumerate(DEFAULT_RETRY_TIERS):
        if tier.topic != normalized:
            continue
        next_index = index + 1
        if next_index >= len(DEFAULT_RETRY_TIERS):
            return None
        return DEFAULT_RETRY_TIERS[next_index].topic
    return None


def build_retry_headers(
    *,
    existing_headers: dict[str, str] | None,
    retry_tier: int,
    retry_attempt: int,
    order_key: str | None = None,
) -> dict[str, str]:
    """Build canonical retry headers while preserving original timestamp."""
    headers = dict(existing_headers or {})
    headers.setdefault(KafkaHeaderMap.ORIGINAL_EVENT_TS_MS, str(int(time.time() * 1000)))
    headers[KafkaHeaderMap.RETRY_TIER] = str(int(max(1, retry_tier)))
    headers[KafkaHeaderMap.RETRY_ATTEMPT] = str(int(max(1, retry_attempt)))
    if order_key:
        headers[KafkaHeaderMap.ORDER_KEY] = str(order_key)
    return headers


def retry_is_due(headers: dict[str, Any] | None, *, now_ms: int | None = None) -> bool:
    """Return whether retry delay budget has elapsed for current tier."""
    if not headers:
        return True
    now = int(now_ms or int(time.time() * 1000))
    original_raw = str(headers.get(KafkaHeaderMap.ORIGINAL_EVENT_TS_MS) or "").strip()
    tier_raw = str(headers.get(KafkaHeaderMap.RETRY_TIER) or "1").strip()
    try:
        original_ms = int(original_raw)
    except (TypeError, ValueError):
        return True
    try:
        tier = max(1, int(tier_raw))
    except (TypeError, ValueError):
        tier = 1
    delay_seconds = DEFAULT_RETRY_TIERS[min(tier - 1, len(DEFAULT_RETRY_TIERS) - 1)].delay_seconds
    return now >= (original_ms + (delay_seconds * 1000))


def should_emit_tombstone(*, success: bool, topic: str) -> bool:
    """Return true when a successful retry should emit a tombstone event."""
    if not success:
        return False
    return topic in {tier.topic for tier in DEFAULT_RETRY_TIERS}
