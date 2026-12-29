"""Kafka event bus implementation for ARIA."""

from __future__ import annotations

import asyncio
import os
import time
from typing import TYPE_CHECKING

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaError

from aria.adapters.kafka.topics import (
    AGENT_COMMAND_TOPIC,
    AGENT_ERROR_TOPIC,
    AGENT_PLAN_TOPIC,
    EYE_PERCEPTION_TOPIC,
    HAND_EXECUTION_TOPIC,
    HAND_OBSERVATION_TOPIC,
    HUMAN_ACTION_TOPIC,
    LEARNING_ARTIFACT_TOPIC,
    SESSION_LIFECYCLE_TOPIC,
)
from aria.config import get_settings
from aria.core.events.baggage_policy import apply_boundary_policy
from aria.core.events.envelope_contract import (
    extract_trace_context,
    inject_trace_context,
    validate_envelope,
)
from aria.core.security.redaction import RedactionFailure, get_shared_redactor
from aria.core.reliability.otel_messaging import messaging_span
from aria.core.resilience.infra_autostart import ensure_infra_services
from aria.models.events import EventEnvelope, EventType
from aria.models.events.envelope import TraceContext as EventTraceContext
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

logger = get_logger(__name__)


def _resolve_timeout_seconds(env_name: str, default: float, *, minimum: float) -> float:
    raw = str(os.getenv(env_name, "")).strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    if value < minimum:
        return minimum
    return value


_KAFKA_CONNECT_TIMEOUT_SECONDS = _resolve_timeout_seconds(
    "ARIA_KAFKA_CONNECT_TIMEOUT_SECONDS",
    20.0,
    minimum=3.0,
)
_KAFKA_PUBLISH_TIMEOUT_SECONDS = _resolve_timeout_seconds(
    "ARIA_KAFKA_PUBLISH_TIMEOUT_SECONDS",
    15.0,
    minimum=1.0,
)


_EVENT_TYPE_TOPIC = {
    EventType.AGENT_COMMAND: AGENT_COMMAND_TOPIC,
    EventType.AGENT_PLAN: AGENT_PLAN_TOPIC,
    EventType.BRAIN_PLAN_CREATED: AGENT_PLAN_TOPIC,
    EventType.BRAIN_STEP_STARTED: AGENT_PLAN_TOPIC,
    EventType.BRAIN_STEP_COMPLETED: AGENT_PLAN_TOPIC,
    EventType.HAND_EXECUTION: HAND_EXECUTION_TOPIC,
    EventType.HAND_EXECUTION_STARTED: HAND_EXECUTION_TOPIC,
    EventType.HAND_EXECUTION_COMPLETED: HAND_EXECUTION_TOPIC,
    EventType.HAND_EXECUTION_FAILED: HAND_EXECUTION_TOPIC,
    EventType.HAND_OBSERVATION: HAND_OBSERVATION_TOPIC,
    EventType.EYE_PERCEPTION: EYE_PERCEPTION_TOPIC,
    EventType.EYE_PERCEPTION_COMPLETED: EYE_PERCEPTION_TOPIC,
    EventType.HUMAN_ACTION: HUMAN_ACTION_TOPIC,
    EventType.HUMAN_ACTION_RECEIVED: HUMAN_ACTION_TOPIC,
    EventType.HUMAN_CORRECTION_RECEIVED: HUMAN_ACTION_TOPIC,
    EventType.HUMAN_FEEDBACK_RECEIVED: HUMAN_ACTION_TOPIC,
    EventType.HITL_EXPIRED: HUMAN_ACTION_TOPIC,
    EventType.LEARNING_ARTIFACT: LEARNING_ARTIFACT_TOPIC,
    EventType.AGENT_ERROR: AGENT_ERROR_TOPIC,
    EventType.ASSISTANT_MESSAGE: SESSION_LIFECYCLE_TOPIC,
    EventType.SESSION_STARTED: SESSION_LIFECYCLE_TOPIC,
    EventType.SESSION_ENDED: SESSION_LIFECYCLE_TOPIC,
}


class EventBus:
    """Async Kafka event bus for ARIA."""

    def __init__(self) -> None:
        """Initialize the event bus with Kafka settings."""
        self.settings = get_settings().kafka
        self._producer: AIOKafkaProducer | None = None
        self._consumers: dict[str, AIOKafkaConsumer] = {}
        self._published_event_keys: dict[str, float] = {}
        self._idempotency_window_seconds = 3600

    async def connect(self) -> None:
        """Initialize Kafka producer."""
        if self._producer is not None:
            return
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self.settings.bootstrap_servers,
            value_serializer=lambda v: None if v is None else v.to_kafka_message(),
            enable_idempotence=True,
            acks="all",
        )
        try:
            await asyncio.wait_for(
                self._producer.start(),
                timeout=_KAFKA_CONNECT_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError as exc:
            self._producer = None
            msg = f"Kafka producer connect timeout after {_KAFKA_CONNECT_TIMEOUT_SECONDS:.1f}s"
            raise RuntimeError(msg) from exc
        logger.info("EventBus connected", servers=self.settings.bootstrap_servers)

    async def disconnect(self) -> None:
        """Close producer and all consumers."""
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None
        for consumer in list(self._consumers.values()):
            await consumer.stop()
        self._consumers.clear()

    async def publish(self, event: EventEnvelope, retries: int = 3) -> None:
        """Publish event to Kafka with retries."""
        if self._producer is None:
            await self.connect()
        topic = self._get_topic_for_event(event.event_type)
        await self.publish_to_topic(topic, event, retries=retries)

    async def publish_to_topic(
        self,
        topic: str,
        event: EventEnvelope,
        retries: int = 3,
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        """Publish event to a specific Kafka topic with retries."""
        redactor = get_shared_redactor()
        try:
            payload_redaction = redactor.redact_payload(event.payload, fail_closed=True)
            metadata_redaction = redactor.redact_payload(event.metadata, fail_closed=True)
        except RedactionFailure as exc:
            logger.error(
                "Redaction failed before Kafka publish",
                code="REDACTION_FAIL_CLOSED",
                event_id=event.event_id,
                topic=topic,
                error=str(exc),
            )
            raise ValueError("Redaction failed before Kafka publish") from exc

        event.payload = payload_redaction.payload
        event.metadata = metadata_redaction.payload
        if payload_redaction.sensitive_hits or metadata_redaction.sensitive_hits:
            event.metadata["redaction_summary"] = {
                "payload_hits": payload_redaction.sensitive_hits,
                "metadata_hits": metadata_redaction.sensitive_hits,
                "payload_fields": payload_redaction.redacted_fields,
                "metadata_fields": metadata_redaction.redacted_fields,
            }

        boundary_trace = apply_boundary_policy(event.trace_context, boundary_name="kafka_publish")
        event.trace_context = EventTraceContext.model_validate(
            boundary_trace.context.model_dump(mode="json"),
        )

        envelope_validation = validate_envelope(
            event,
            strict_mode=self.settings.envelope_strict_mode,
            allow_legacy_envelope=self.settings.allow_legacy_envelope,
        )
        if not envelope_validation.valid:
            logger.error(
                "Envelope validation failed before publish",
                code="ENVELOPE_VALIDATION_FAILED",
                event_id=event.event_id,
                topic=topic,
                errors=envelope_validation.errors,
            )
            msg = "; ".join(envelope_validation.errors) or "Invalid event envelope"
            if self.settings.envelope_strict_mode and not self.settings.allow_legacy_envelope:
                raise ValueError(msg)
        if envelope_validation.warnings:
            logger.warning(
                "Envelope validation warnings before publish",
                code="ENVELOPE_TRACE_CONTEXT_MISSING",
                event_id=event.event_id,
                topic=topic,
                warnings=envelope_validation.warnings,
            )

        producer = self._producer
        if producer is None:
            await self.connect()
            producer = self._producer
        if producer is None:
            msg = "Kafka producer is not available"
            raise RuntimeError(msg)
        event_key = str(event.event_key or "").strip()
        message_key = str(event_key or event.idempotency_key or event.trace_id).strip()
        if event_key and self._is_duplicate_event_key(event_key):
            logger.debug(
                "Duplicate event skipped by idempotency key",
                event_id=event.event_id,
                event_key=event_key,
                topic=topic,
            )
            return
        key = message_key.encode("utf-8")
        headers = inject_trace_context(event.trace_context, boundary_name="kafka_publish")
        for key_name, value in (extra_headers or {}).items():
            if value is None:
                continue
            headers.append((str(key_name), str(value).encode("utf-8")))

        attempt = 0
        while attempt < retries:
            try:
                with messaging_span(
                    "kafka.publish",
                    attributes={
                        "messaging.system": "kafka",
                        "messaging.operation": "send",
                        "messaging.destination.name": topic,
                        "aria.run_id": event.run_id,
                        "aria.step_id": event.step_id,
                        "aria.action_id": event.action_id,
                        "aria.operation_id": event.operation_id,
                        "aria.idempotency_key": event.idempotency_key,
                    },
                    link_contexts=self._trace_link_contexts(event.trace_context),
                ):
                    await asyncio.wait_for(
                        producer.send_and_wait(topic, event, key=key, headers=headers),
                        timeout=_KAFKA_PUBLISH_TIMEOUT_SECONDS,
                    )
            except (KafkaError, asyncio.TimeoutError) as exc:
                attempt += 1
                logger.warning(
                    "Publish failed",
                    event_type=event.event_type.value,
                    event_id=event.event_id,
                    topic=topic,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt >= retries:
                    raise
                await asyncio.sleep(0.5 * attempt)
            else:
                logger.debug(
                    "Event published",
                    event_type=event.event_type.value,
                    event_id=event.event_id,
                    topic=topic,
                )
                if event_key:
                    self._published_event_keys[event_key] = time.monotonic()
                return

    async def publish_tombstone(
        self,
        *,
        topic: str,
        key: str,
        retries: int = 3,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Publish a tombstone record (value=None) for compaction-friendly topics."""
        producer = self._producer
        if producer is None:
            await self.connect()
            producer = self._producer
        if producer is None:
            msg = "Kafka producer is not available"
            raise RuntimeError(msg)
        raw_headers = [
            (str(header_key), str(header_value).encode("utf-8"))
            for header_key, header_value in (headers or {}).items()
            if header_value is not None
        ]
        attempt = 0
        encoded_key = str(key).encode("utf-8")
        while attempt < retries:
            try:
                with messaging_span(
                    "kafka.publish.tombstone",
                    attributes={
                        "messaging.system": "kafka",
                        "messaging.operation": "send",
                        "messaging.operation.type": "tombstone",
                        "messaging.destination.name": topic,
                    },
                ):
                    await asyncio.wait_for(
                        producer.send_and_wait(topic, None, key=encoded_key, headers=raw_headers),
                        timeout=_KAFKA_PUBLISH_TIMEOUT_SECONDS,
                    )
                return
            except (KafkaError, asyncio.TimeoutError) as exc:
                attempt += 1
                if attempt >= retries:
                    raise
                logger.warning(
                    "Tombstone publish failed; retrying",
                    topic=topic,
                    attempt=attempt,
                    error=str(exc),
                )
                await asyncio.sleep(0.5 * attempt)

    def _is_duplicate_event_key(self, event_key: str) -> bool:
        now = time.monotonic()
        stale = [
            key
            for key, ts in self._published_event_keys.items()
            if (now - ts) > self._idempotency_window_seconds
        ]
        for key in stale:
            self._published_event_keys.pop(key, None)
        return event_key in self._published_event_keys

    def _get_topic_for_event(self, event_type: EventType) -> str:
        """Map event type to Kafka topic."""
        return _EVENT_TYPE_TOPIC.get(event_type, AGENT_ERROR_TOPIC)

    async def subscribe(
        self,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
        group_id: str | None = None,
    ) -> None:
        """Subscribe to topics and invoke handler for each event."""
        consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=self.settings.bootstrap_servers,
            group_id=group_id or self.settings.consumer_group,
            auto_offset_reset=self.settings.auto_offset_reset,
            enable_auto_commit=True,
            value_deserializer=EventEnvelope.from_kafka_message,
        )
        await consumer.start()

        consumer_key = ",".join(sorted(topics))
        self._consumers[consumer_key] = consumer

        try:
            async for msg in consumer:
                try:
                    header_trace_context = extract_trace_context(getattr(msg, "headers", None))
                    with messaging_span(
                        "kafka.subscribe.receive",
                        attributes={
                            "messaging.system": "kafka",
                            "messaging.operation": "receive",
                            "messaging.destination.name": msg.topic,
                            "messaging.kafka.partition": getattr(msg, "partition", None),
                            "messaging.kafka.offset": getattr(msg, "offset", None),
                            "messaging.kafka.consumer_group": group_id or self.settings.consumer_group,
                        },
                        link_contexts=self._trace_link_contexts(msg.value.trace_context, header_trace_context),
                    ):
                        validation = validate_envelope(
                            msg.value,
                            expected_trace_context=header_trace_context,
                            strict_mode=self.settings.envelope_strict_mode,
                            allow_legacy_envelope=self.settings.allow_legacy_envelope,
                        )
                        if not validation.valid:
                            logger.warning(
                                "Consumed invalid envelope; skipping event",
                                code="ENVELOPE_VALIDATION_FAILED",
                                event_id=getattr(msg.value, "event_id", None),
                                topics=topics,
                                errors=validation.errors,
                            )
                            if self.settings.envelope_strict_mode and not self.settings.allow_legacy_envelope:
                                continue
                        if validation.warnings:
                            logger.warning(
                                "Consumed envelope warning",
                                code="ENVELOPE_TRACE_CONTEXT_MISSING",
                                event_id=getattr(msg.value, "event_id", None),
                                topics=topics,
                                warnings=validation.warnings,
                            )
                        await handler(msg.value)
                except Exception as exc:
                    event_id = getattr(msg.value, "event_id", None)
                    logger.exception(
                        "Handler error",
                        event_id=event_id,
                        error=str(exc),
                    )
        except Exception as exc:
            logger.exception("Consumer error", topics=topics, error=str(exc))
            raise
        finally:
            await consumer.stop()
            self._consumers.pop(consumer_key, None)

    @staticmethod
    def _trace_link_contexts(*contexts: object) -> list[dict[str, str]]:
        links: list[dict[str, str]] = []
        seen: set[str] = set()
        for context in contexts:
            traceparent = str(getattr(context, "traceparent", "") or "").strip()
            if not traceparent or traceparent in seen:
                continue
            tracestate = str(getattr(context, "tracestate", "") or "").strip()
            payload: dict[str, str] = {"traceparent": traceparent}
            if tracestate:
                payload["tracestate"] = tracestate
            links.append(payload)
            seen.add(traceparent)
        return links


_event_bus: EventBus | None = None
_event_bus_loop: asyncio.AbstractEventLoop | None = None
_event_bus_lock: asyncio.Lock | None = None
_event_bus_lock_loop: asyncio.AbstractEventLoop | None = None


def _get_loop_lock() -> asyncio.Lock:
    global _event_bus_lock, _event_bus_lock_loop  # noqa: PLW0603
    loop = asyncio.get_running_loop()
    if _event_bus_lock is None or _event_bus_lock_loop is not loop:
        _event_bus_lock = asyncio.Lock()
        _event_bus_lock_loop = loop
    return _event_bus_lock


async def get_event_bus() -> EventBus:
    """Return a singleton EventBus instance."""
    global _event_bus, _event_bus_loop  # noqa: PLW0603
    current_loop = asyncio.get_running_loop()
    async with _get_loop_lock():
        if _event_bus is not None and _event_bus_loop is not current_loop:
            try:
                await _event_bus.disconnect()
            except RuntimeError as exc:
                if "Event loop is closed" not in str(exc):
                    raise
            _event_bus = None

        if _event_bus is None:
            _event_bus = EventBus()
            try:
                await _event_bus.connect()
            except Exception as exc:
                logger.warning(
                    "Kafka connection failed; attempting infrastructure auto-start",
                    error=str(exc),
                )
                restarted = await ensure_infra_services(["kafka"])
                if not restarted:
                    _event_bus = None
                    raise
                await _event_bus.connect()
            _event_bus_loop = current_loop
        return _event_bus
