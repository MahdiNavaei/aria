"""Kafka consumer utilities with reliability semantics."""

from __future__ import annotations

import asyncio
import os
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaError

from aria.adapters.kafka.event_bus import EventBus, get_event_bus
from aria.adapters.kafka.topics import DLQ_TOPIC
from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.events.envelope_contract import extract_trace_context, validate_envelope
from aria.core.reliability.backpressure import InflightBackpressure, TokenBucketLimiter, load_rate_limits
from aria.core.reliability.circuit_bulkhead import (
    BulkheadRejectedError,
    CircuitOpenError,
    DependencyResilienceGuard,
)
from aria.core.reliability.dlq_router import RunQuarantineManager, build_dlq_event
from aria.core.reliability.idempotency import IdempotencyCoordinator
from aria.core.reliability.metrics import (
    breaker_failure_rate,
    breaker_open_duration_seconds,
    breaker_state_changes_total,
    breaker_open_seconds,
    breaker_open_total,
    bulkhead_queue_depth,
    bulkhead_rejections_total,
    dlq_rate_total,
    duplicate_dedup_hits,
    idempotency_inprogress_age_seconds,
    record_ordered_retry_barrier_event,
    record_quarantine_event,
    record_retry_stream_route,
    pause_resume_events_total,
)
from aria.core.reliability.ordered_retry import OrderedRetryBarrier
from aria.core.reliability.otel_messaging import messaging_span
from aria.core.reliability.retry_policy import ErrorClass, RetryPolicyEngine
from aria.core.reliability.retry_stream import (
    RetryRoute,
    build_retry_headers,
    classify_retry_route,
    retry_is_due,
    should_emit_tombstone,
)
from aria.core.teacher_judge.kafka_contracts import KafkaHeaderMap, KafkaTopicMap
from aria.core.resilience.circuit_breaker import get_circuit_breaker
from aria.models.events import EventEnvelope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _env_int(name: str, default: int, *, minimum: int = 1) -> int:
    raw = str(os.getenv(name, "")).strip()
    if not raw:
        return max(minimum, default)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return max(minimum, default)
    return max(minimum, value)


class EventConsumer:
    """Consumer wrapper with idempotency, retry policy, DLQ, and backpressure."""

    def __init__(
        self,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
        group_id: str | None = None,
        max_retries: int = 3,
        dlq_topic: str = DLQ_TOPIC,
        *,
        handler_version: str = "aria-consumer-v2",
    ) -> None:
        self._topics = topics
        self._handler = handler
        self._group_id = group_id
        self._max_retries = max(1, int(max_retries))
        self._dlq_topic = dlq_topic
        self._consumer: AIOKafkaConsumer | None = None
        self._running = False
        self._settings = EventBus().settings
        self._handler_version = str(handler_version)

        self._retry_engine = RetryPolicyEngine.from_file()
        self._idempotency = IdempotencyCoordinator()
        self._quarantine = RunQuarantineManager()
        self._rate_limiter, self._inflight_controller = load_rate_limits()
        self._bulkhead_guard = DependencyResilienceGuard()
        self._run_retry_budget_spent: dict[str, int] = defaultdict(int)
        self._max_inflight = max(
            int(self._inflight_controller.config.max_inflight),
            _env_int("ARIA_CONSUMER_MAX_INFLIGHT", self._inflight_controller.config.max_inflight),
        )
        self._consumer_group = self._group_id or self._settings.consumer_group
        tj_retry = get_settings().teacher_judge.retry
        self._ordered_retry_enabled = bool(tj_retry.enabled) and not is_feature_enabled(
            "PHASE10_KILL_SWITCH_DISABLE_ORDERED_RETRY",
        )
        self._ordered_retry_barrier = OrderedRetryBarrier(
            marker_ttl_seconds=int(tj_retry.marker_ttl_seconds),
            max_pending_events=int(tj_retry.max_pending_events),
        )
        self._breaker_open_started_at: dict[str, float] = {}

    @property
    def running(self) -> bool:
        """Return whether the consumer is currently running."""
        return self._running

    async def start(self) -> None:
        """Start consuming messages."""
        if self._running:
            return

        kafka_settings = EventBus().settings

        self._consumer = AIOKafkaConsumer(
            *self._topics,
            bootstrap_servers=kafka_settings.bootstrap_servers,
            group_id=self._group_id or kafka_settings.consumer_group,
            auto_offset_reset=kafka_settings.auto_offset_reset,
            enable_auto_commit=True,
            value_deserializer=EventEnvelope.from_kafka_message,
        )
        await self._consumer.start()
        self._running = True
        logger.info("EventConsumer started", topics=self._topics)

    async def stop(self) -> None:
        """Stop consuming messages."""
        if self._consumer is not None:
            await self._consumer.stop()
        self._consumer = None
        self._running = False

    async def run(self) -> None:
        """Consume messages until stopped."""
        if self._consumer is None:
            await self.start()

        if self._consumer is None:
            msg = "Consumer failed to initialize"
            raise RuntimeError(msg)

        inflight: set[asyncio.Task[None]] = set()
        paused = False
        try:
            async for msg in self._consumer:
                while len(inflight) >= self._max_inflight:
                    if not paused:
                        paused = await self._pause_consumer_if_supported()
                    done, _ = await asyncio.wait(inflight, return_when=asyncio.FIRST_COMPLETED)
                    for task in done:
                        inflight.discard(task)
                if paused and self._inflight_controller.should_resume(len(inflight)):
                    await self._resume_consumer_if_supported()
                    paused = False

                task = asyncio.create_task(self._process_message(msg))
                inflight.add(task)
                task.add_done_callback(inflight.discard)
                if not paused and self._inflight_controller.should_pause(len(inflight)):
                    paused = await self._pause_consumer_if_supported()
        except KafkaError as exc:
            logger.exception("Consumer error", error=str(exc))
            raise
        finally:
            if inflight:
                await asyncio.gather(*inflight, return_exceptions=True)
            await self.stop()

    async def _process_message(self, message: Any) -> None:  # noqa: ANN401
        event = message.value
        raw_headers = getattr(message, "headers", None)
        header_trace_context = extract_trace_context(raw_headers)
        headers = self._decode_headers(raw_headers)
        message_meta = {
            "partition": getattr(message, "partition", None),
            "offset": getattr(message, "offset", None),
            "topic": getattr(message, "topic", None),
            "consumer_group": self._consumer_group,
            "headers": headers,
        }
        if self._is_retry_topic(message_meta["topic"]) and not retry_is_due(headers):
            await self._requeue_retry_not_due(event, message_meta=message_meta)
            return
        with messaging_span(
            "kafka.consume.process",
            attributes={
                "messaging.system": "kafka",
                "messaging.operation": "process",
                "messaging.destination.name": message_meta["topic"],
                "messaging.kafka.partition": message_meta["partition"],
                "messaging.kafka.offset": message_meta["offset"],
                "messaging.kafka.consumer_group": message_meta["consumer_group"],
                "aria.run_id": event.run_id,
                "aria.step_id": event.step_id,
                "aria.action_id": event.action_id,
                "aria.operation_id": event.operation_id,
            },
            link_contexts=self._trace_link_contexts(header_trace_context=header_trace_context, event=event),
        ):
            validation = validate_envelope(
                event,
                expected_trace_context=header_trace_context,
                strict_mode=self._settings.envelope_strict_mode,
                allow_legacy_envelope=self._settings.allow_legacy_envelope,
            )
        if not validation.valid:
            logger.warning(
                "Skipping invalid event envelope",
                code="ENVELOPE_VALIDATION_FAILED",
                event_id=getattr(event, "event_id", None),
                errors=validation.errors,
            )
            if self._settings.envelope_strict_mode and not self._settings.allow_legacy_envelope:
                await self._send_to_dlq(
                    event,
                    ValueError("invalid_envelope"),
                    failure_class="VALIDATION",
                    reason_code="invalid_envelope",
                    attempts=1,
                    retry_history=[],
                    message_meta=message_meta,
                )
                return
        if validation.warnings:
            logger.warning(
                "Envelope warning while consuming",
                code="ENVELOPE_TRACE_CONTEXT_MISSING",
                event_id=getattr(event, "event_id", None),
                warnings=validation.warnings,
            )
        await self._handle_message(event, message_meta=message_meta)

    async def _handle_message(self, event: EventEnvelope, *, message_meta: dict[str, Any] | None = None) -> None:
        run_id = str(event.run_id or event.session_id or "")
        headers = self._headers_from_meta(message_meta or {})
        header_retry_attempt = self._header_retry_attempt(headers)
        order_key = self._resolve_order_key(event, headers=headers)
        if (
            self._ordered_retry_enabled
            and order_key
            and not self._is_retry_topic((message_meta or {}).get("topic"))
        ):
            redirect_decision = await self._ordered_retry_barrier.should_redirect(order_key=order_key)
            if redirect_decision.redirect_to_retry:
                await self._route_existing_order_key_to_retry(
                    event,
                    order_key=order_key,
                    message_meta=message_meta,
                    retry_attempt=max(1, header_retry_attempt + 1),
                )
                return
        if run_id and await self._quarantine.is_quarantined(run_id):
            await self._send_to_dlq(
                event,
                RuntimeError("run_quarantined"),
                failure_class="POLICY",
                reason_code="run_quarantined",
                attempts=1,
                retry_history=[],
                message_meta=message_meta,
            )
            return

        reservation = await self._idempotency.reserve_for_event(event)
        if not reservation.acquired:
            duplicate_dedup_hits.labels(operation=reservation.operation).inc()
            if reservation.inprogress_age_seconds is not None:
                idempotency_inprogress_age_seconds.labels(operation=reservation.operation).set(
                    float(reservation.inprogress_age_seconds),
                )
            logger.info(
                "Duplicate or in-progress event skipped by idempotency guard",
                event_id=event.event_id,
                key=reservation.key,
                status=reservation.status.value,
                reason=reservation.reason,
            )
            return

        started = time.monotonic()
        attempts = 0
        retry_history: list[dict[str, Any]] = []
        run_retry_spent = self._run_retry_budget_spent.get(run_id, 0)
        while attempts < self._max_retries:
            attempts += 1
            try:
                await self._enforce_rate_limit(event)
                await self._execute_under_bulkhead(event)
            except Exception as exc:  # noqa: BLE001
                decision = self._retry_engine.decide(
                    operation=reservation.operation,
                    exc=exc,
                    attempt=attempts,
                    started_monotonic=started,
                    run_retry_count=run_retry_spent,
                )
                retry_history.append(
                    {
                        "attempt": attempts,
                        "error": str(exc),
                        "error_type": exc.__class__.__name__,
                        "decision": decision.reason,
                        "retry": decision.should_retry,
                        "delay_seconds": decision.delay_seconds,
                    },
                )
                if decision.should_retry:
                    if message_meta is not None:
                        routed = await self._route_to_retry_stream(
                            event,
                            attempts=attempts,
                            retry_attempt=max(1, header_retry_attempt + attempts),
                            exc=exc,
                            message_meta=message_meta,
                            order_key=order_key,
                        )
                        if routed:
                            await self._idempotency.expire(
                                key=reservation.key,
                                owner=reservation.owner,
                                operation=reservation.operation,
                                reason="routed_to_retry_stream",
                            )
                            return
                    if attempts >= self._max_retries:
                        decision = decision.__class__(
                            should_retry=False,
                            delay_seconds=0.0,
                            reason="max_attempts_exceeded",
                            error_class=decision.error_class,
                        )
                    else:
                        run_retry_spent += 1
                        self._run_retry_budget_spent[run_id] = run_retry_spent
                        if decision.delay_seconds > 0:
                            await asyncio.sleep(decision.delay_seconds)
                        continue

                await self._idempotency.expire(
                    key=reservation.key,
                    owner=reservation.owner,
                    operation=reservation.operation,
                    reason=decision.reason,
                )
                if run_id:
                    quarantine = await self._quarantine.record_failure(run_id, reason=decision.reason)
                    record_quarantine_event(reason_code=decision.reason, quarantined=quarantine.quarantined)
                    logger.warning(
                        "Run failure recorded",
                        run_id=run_id,
                        failures=quarantine.failures,
                        threshold=quarantine.threshold,
                        quarantined=quarantine.quarantined,
                    )
                await self._send_to_dlq(
                    event,
                    exc,
                    failure_class=self._failure_class(decision.error_class, exc),
                    reason_code=self._reason_code(exc),
                    attempts=attempts,
                    retry_history=retry_history,
                    message_meta=message_meta,
                )
                return
            else:
                await self._idempotency.complete(
                    key=reservation.key,
                    owner=reservation.owner,
                    operation=reservation.operation,
                    result_payload={
                        "event_id": event.event_id,
                        "attempts": attempts,
                        "handled_at": time.time(),
                    },
                )
                if run_id:
                    await self._quarantine.clear(run_id)
                    self._run_retry_budget_spent[run_id] = 0
                if self._is_retry_topic((message_meta or {}).get("topic")):
                    await self._emit_retry_success_tombstone(event, message_meta=message_meta)
                    if self._ordered_retry_enabled and order_key:
                        await self._ordered_retry_barrier.ack_processed(
                            order_key=order_key,
                            event_id=event.event_id,
                        )
                return

    async def _execute_under_bulkhead(self, event: EventEnvelope) -> None:
        pool = self._resolve_bulkhead_pool(event)
        dependency = self._resolve_dependency_name(event)
        breaker = self._bulkhead_guard.breaker_for(dependency)
        state_before = breaker._state.name  # noqa: SLF001
        bulkhead_queue_depth.labels(pool=pool).set(0.0)
        try:
            await self._bulkhead_guard.run(
                pool=pool,
                dependency_name=dependency,
                call=lambda: self._handler(event),
            )
        except BulkheadRejectedError:
            bulkhead_queue_depth.labels(pool=pool).set(1.0)
            bulkhead_rejections_total.labels(pool=pool).inc()
            raise
        except CircuitOpenError:
            breaker_open_seconds.labels(dependency=dependency).set(float(breaker._config.recovery_timeout_seconds))  # noqa: SLF001
            breaker_open_total.labels(dependency=dependency).inc()
            breaker_open_duration_seconds.labels(dependency=dependency).observe(
                float(breaker._config.recovery_timeout_seconds),  # noqa: SLF001
            )
            raise
        except Exception:
            raise
        finally:
            state_after = breaker._state.name  # noqa: SLF001
            failure_rate = float(min(1.0, float(breaker._failures) / float(max(1, breaker._config.failure_threshold))))  # noqa: SLF001
            breaker_failure_rate.labels(dependency=dependency).set(failure_rate)
            self._record_breaker_transition(
                dependency=dependency,
                state_before=state_before,
                state_after=state_after,
            )

    async def _enforce_rate_limit(self, event: EventEnvelope) -> None:
        key = self._resolve_rate_limit_key(event)
        decision = await self._rate_limiter.consume(key, cost=1.0)
        if decision.allowed:
            return
        msg = f"rate_limited:{key}:{decision.retry_after_seconds:.3f}"
        raise RuntimeError(msg)

    def _resolve_bulkhead_pool(self, event: EventEnvelope) -> str:
        metadata = event.metadata if isinstance(event.metadata, dict) else {}
        if isinstance(metadata.get("bulkhead_pool"), str):
            return str(metadata["bulkhead_pool"])
        event_type = event.event_type.value
        if event_type.startswith("hand.execution"):
            payload = event.payload if isinstance(event.payload, dict) else {}
            capability = str(payload.get("capability_id") or payload.get("capability") or "")
            if capability.startswith("desktop."):
                return "os_automation"
            if capability.startswith("web."):
                return "browser_automation"
        if event_type.startswith("eye."):
            return "vision_ocr"
        return "network_api"

    def _resolve_dependency_name(self, event: EventEnvelope) -> str:
        metadata = event.metadata if isinstance(event.metadata, dict) else {}
        if isinstance(metadata.get("dependency_name"), str) and metadata["dependency_name"].strip():
            return str(metadata["dependency_name"])
        payload = event.payload if isinstance(event.payload, dict) else {}
        capability = str(payload.get("capability_id") or payload.get("capability") or "").strip()
        if capability:
            return capability
        return "event_handler"

    def _resolve_rate_limit_key(self, event: EventEnvelope) -> str:
        pool = self._resolve_bulkhead_pool(event)
        metadata = event.metadata if isinstance(event.metadata, dict) else {}
        host = str(metadata.get("target_host") or metadata.get("host") or "").strip()
        if host:
            return f"{pool}:{host}"
        return pool

    async def _pause_consumer_if_supported(self) -> bool:
        consumer = self._consumer
        if consumer is None:
            return False
        assignment = consumer.assignment()
        if not assignment:
            return False
        try:
            consumer.pause(*assignment)
            logger.warning("Consumer paused due to backpressure", partitions=len(assignment))
            pause_resume_events_total.labels(action="pause").inc()
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Consumer pause failed", error=str(exc))
            return False

    async def _resume_consumer_if_supported(self) -> None:
        consumer = self._consumer
        if consumer is None:
            return
        assignment = consumer.assignment()
        if not assignment:
            return
        try:
            consumer.resume(*assignment)
            logger.info("Consumer resumed after backpressure relief", partitions=len(assignment))
            pause_resume_events_total.labels(action="resume").inc()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Consumer resume failed", error=str(exc))

    async def _send_to_dlq(
        self,
        event: EventEnvelope,
        exc: BaseException,
        *,
        failure_class: str,
        reason_code: str,
        attempts: int,
        retry_history: list[dict[str, Any]],
        message_meta: dict[str, Any] | None,
    ) -> None:
        try:
            bus = await get_event_bus()
            dlq_event = build_dlq_event(
                original_event=event,
                exc=exc,
                failure_class=failure_class,
                reason_code=reason_code,
                attempts=attempts,
                retry_history=retry_history,
                handler_version=self._handler_version,
                build_id=os.getenv("ARIA_BUILD_ID", "dev"),
                consumer_group=self._consumer_group,
                partition=message_meta.get("partition") if isinstance(message_meta, dict) else None,
                offset=message_meta.get("offset") if isinstance(message_meta, dict) else None,
            )
            await bus.publish_to_topic(self._dlq_topic, dlq_event)
            dlq_rate_total.labels(failure_class=failure_class, reason_code=reason_code).inc()
            logger.info(
                "Event sent to DLQ",
                event_id=event.event_id,
                topic=self._dlq_topic,
                failure_class=failure_class,
                reason_code=reason_code,
                attempts=attempts,
            )
        except (OSError, KafkaError) as dlq_exc:
            logger.exception("Failed to send event to DLQ", error=str(dlq_exc))

    async def _route_to_retry_stream(
        self,
        event: EventEnvelope,
        *,
        attempts: int,
        retry_attempt: int,
        exc: BaseException,
        message_meta: dict[str, Any],
        order_key: str | None,
    ) -> bool:
        failure_class = self._failure_class(ErrorClass.TRANSIENT, exc)
        routing = classify_retry_route(failure_class=failure_class, retry_attempt=retry_attempt)
        if routing.route is RetryRoute.DLQ:
            record_retry_stream_route(tier=0, route="dlq", reason=routing.reason)
            return False
        headers = build_retry_headers(
            existing_headers=self._headers_from_meta(message_meta),
            retry_tier=routing.tier,
            retry_attempt=retry_attempt,
            order_key=order_key,
        )
        record_retry_stream_route(tier=routing.tier, route="retry", reason=routing.reason)
        if self._ordered_retry_enabled and order_key:
            await self._ordered_retry_barrier.mark_in_retry(
                order_key=order_key,
                event_id=event.event_id,
            )
            record_ordered_retry_barrier_event(action="mark_in_retry")
        bus = await get_event_bus()
        await bus.publish_to_topic(routing.topic, event, extra_headers=headers)
        logger.info(
            "Event routed to retry stream",
            event_id=event.event_id,
            retry_topic=routing.topic,
            retry_tier=routing.tier,
            retry_attempt=retry_attempt,
            order_key=order_key,
        )
        return True

    async def _route_existing_order_key_to_retry(
        self,
        event: EventEnvelope,
        *,
        order_key: str,
        message_meta: dict[str, Any] | None,
        retry_attempt: int,
    ) -> None:
        headers = build_retry_headers(
            existing_headers=self._headers_from_meta(message_meta or {}),
            retry_tier=1,
            retry_attempt=max(1, int(retry_attempt)),
            order_key=order_key,
        )
        bus = await get_event_bus()
        await bus.publish_to_topic(KafkaTopicMap.RETRY_T1, event, extra_headers=headers)
        await self._ordered_retry_barrier.mark_in_retry(order_key=order_key, event_id=event.event_id)
        record_retry_stream_route(tier=1, route="retry", reason="order_key_in_retry")
        record_ordered_retry_barrier_event(action="redirect_existing")
        logger.info(
            "Event redirected to retry stream due to active order key barrier",
            event_id=event.event_id,
            order_key=order_key,
        )

    async def _requeue_retry_not_due(self, event: EventEnvelope, *, message_meta: dict[str, Any]) -> None:
        topic = str(message_meta.get("topic") or KafkaTopicMap.RETRY_T1)
        headers = self._headers_from_meta(message_meta)
        bus = await get_event_bus()
        await bus.publish_to_topic(topic, event, extra_headers=headers)
        logger.info(
            "Retry event requeued because delay window not satisfied",
            event_id=event.event_id,
            topic=topic,
        )

    async def _emit_retry_success_tombstone(self, event: EventEnvelope, *, message_meta: dict[str, Any] | None) -> None:
        topic = str((message_meta or {}).get("topic") or "")
        if not should_emit_tombstone(success=True, topic=topic):
            return
        key = str(event.event_key or event.idempotency_key or event.event_id)
        headers = self._headers_from_meta(message_meta or {})
        bus = await get_event_bus()
        await bus.publish_tombstone(topic=topic, key=key, headers=headers)

    @staticmethod
    def _resolve_order_key(event: EventEnvelope, *, headers: dict[str, str] | None = None) -> str | None:
        metadata = event.metadata if isinstance(event.metadata, dict) else {}
        payload = event.payload if isinstance(event.payload, dict) else {}
        order_key = (
            (headers or {}).get(KafkaHeaderMap.ORDER_KEY)
            or metadata.get("order_key")
            or payload.get("order_key")
            or payload.get("resource_id")
            or payload.get("tool_session_id")
        )
        if order_key is None:
            return None
        value = str(order_key).strip()
        return value or None

    @staticmethod
    def _decode_headers(raw_headers: Any) -> dict[str, str]:  # noqa: ANN401
        headers: dict[str, str] = {}
        if not isinstance(raw_headers, list):
            return headers
        for item in raw_headers:
            if not isinstance(item, tuple) or len(item) != 2:
                continue
            key, value = item
            if value is None:
                continue
            key_name = str(key)
            if isinstance(value, bytes):
                headers[key_name] = value.decode("utf-8", errors="ignore")
            else:
                headers[key_name] = str(value)
        return headers

    @staticmethod
    def _headers_from_meta(message_meta: dict[str, Any]) -> dict[str, str]:
        raw = message_meta.get("headers")
        if isinstance(raw, dict):
            return {str(k): str(v) for k, v in raw.items()}
        return {}

    @staticmethod
    def _header_retry_attempt(headers: dict[str, str] | None) -> int:
        raw = str((headers or {}).get(KafkaHeaderMap.RETRY_ATTEMPT) or "").strip()
        try:
            return max(0, int(raw))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _is_retry_topic(topic: str | None) -> bool:
        return str(topic or "").strip() in {
            KafkaTopicMap.RETRY_T1,
            KafkaTopicMap.RETRY_T2,
            KafkaTopicMap.RETRY_T3,
        }

    @staticmethod
    def _reason_code(exc: BaseException) -> str:
        message = str(exc).strip().lower()
        if "invalid_envelope" in message or "validation" in message:
            return "invalid_envelope"
        if "timeout" in message:
            return "timeout"
        if "circuit_open" in message:
            return "dependency_circuit_open"
        if "bulkhead_saturated" in message:
            return "dependency_bulkhead_saturated"
        if "rate_limited" in message:
            return "rate_limited"
        if "quarantined" in message:
            return "run_quarantined"
        if "permission" in message or "forbidden" in message:
            return "policy_denied"
        return "unknown_error"

    @staticmethod
    def _failure_class(error_class: ErrorClass, exc: BaseException) -> str:
        if error_class is ErrorClass.TRANSIENT:
            return "TRANSIENT_DEP"
        code = EventConsumer._reason_code(exc)
        if code in {"invalid_envelope"}:
            return "VALIDATION"
        if code in {"policy_denied", "run_quarantined"}:
            return "POLICY"
        if code in {"timeout"}:
            return "TIMEOUT"
        return "PERM_DEP"

    @staticmethod
    def _trace_link_contexts(*, header_trace_context: Any, event: EventEnvelope) -> list[dict[str, str]]:  # noqa: ANN401
        contexts: list[dict[str, str]] = []
        seen: set[str] = set()
        candidates = [header_trace_context, event.trace_context]
        for candidate in candidates:
            traceparent = str(getattr(candidate, "traceparent", "") or "").strip()
            if not traceparent or traceparent in seen:
                continue
            tracestate = str(getattr(candidate, "tracestate", "") or "").strip()
            payload: dict[str, str] = {"traceparent": traceparent}
            if tracestate:
                payload["tracestate"] = tracestate
            contexts.append(payload)
            seen.add(traceparent)
        return contexts

    def _record_breaker_transition(
        self,
        *,
        dependency: str,
        state_before: str,
        state_after: str,
    ) -> None:
        if state_before == state_after:
            return
        before = str(state_before).upper()
        after = str(state_after).upper()
        breaker_state_changes_total.labels(
            dependency=dependency,
            from_state=before,
            to_state=after,
        ).inc()
        if after == "OPEN":
            self._breaker_open_started_at[dependency] = time.monotonic()
            event_code = "BREAKER_TRANSITION_CLOSED_TO_OPEN"
        elif before == "OPEN" and after == "HALF_OPEN":
            event_code = "BREAKER_TRANSITION_OPEN_TO_HALF_OPEN"
            started = self._breaker_open_started_at.get(dependency)
            if started is not None:
                breaker_open_duration_seconds.labels(dependency=dependency).observe(
                    max(0.0, time.monotonic() - float(started)),
                )
        elif before == "HALF_OPEN" and after == "CLOSED":
            event_code = "BREAKER_TRANSITION_HALF_OPEN_TO_CLOSED"
            self._breaker_open_started_at.pop(dependency, None)
        else:
            event_code = "BREAKER_STATE_CHANGED"
        logger.info(
            "Breaker state transition observed",
            code=event_code,
            dependency=dependency,
            from_state=before,
            to_state=after,
        )
