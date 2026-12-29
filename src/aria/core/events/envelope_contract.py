"""Canonical Kafka envelope helpers for ARIA events."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.events.baggage_policy import apply_boundary_policy
from aria.core.events.trace_context import (
    TraceContextModel,
    TraceContextSanitizationResult,
    validate_and_sanitize,
)
from aria.models.events import EventEnvelope, EventType
from aria.models.events.envelope import TraceContext as EventTraceContext

_TRACEPARENT_HEADER = "traceparent"
_TRACESTATE_HEADER = "tracestate"
_BAGGAGE_HEADER = "baggage"


class EnvelopeValidationResult(BaseModel):
    """Result of envelope contract validation."""

    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def _normalize_trace_context(
    trace_context: TraceContextModel | BaseModel | dict[str, Any] | None,
) -> TraceContextModel:
    if isinstance(trace_context, TraceContextModel):
        return trace_context
    if isinstance(trace_context, BaseModel):
        return TraceContextModel.model_validate(trace_context.model_dump(mode="json"))
    if isinstance(trace_context, dict):
        return TraceContextModel.model_validate(trace_context)
    return TraceContextModel()


def _sanitize_trace_context(
    trace_context: TraceContextModel | BaseModel | dict[str, Any] | None,
) -> TraceContextSanitizationResult:
    return validate_and_sanitize(trace_context)


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None


def _hex_digest(value: str, *, size: int) -> str:
    raw = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return raw[:size]


def _build_traceparent(trace_id: str, event_id: str) -> str:
    trace_hex = _hex_digest(str(trace_id), size=32)
    span_hex = _hex_digest(str(event_id), size=16)
    return f"00-{trace_hex}-{span_hex}-01"


def _deterministic_operation_id(*, run_id: str, step_id: str | None, event_type: EventType) -> str:
    seed = f"{run_id}:{step_id or 'step'}:{event_type.value}"
    return f"op_{_hex_digest(seed, size=24)}"


def _deterministic_action_id(*, payload: dict[str, Any], event_id: str) -> str:
    candidate = payload.get("action_id") or payload.get("call_id") or payload.get("request_id") or event_id
    return str(candidate)


def _deterministic_idempotency_key(*, operation_id: str, action_id: str, causation_id: str) -> str:
    seed = f"{operation_id}:{action_id}:{causation_id}"
    return f"idmp_{_hex_digest(seed, size=32)}"


def normalize_envelope_identifiers(
    envelope: EventEnvelope | dict[str, Any],
    *,
    strict_mode: bool,
) -> EnvelopeValidationResult:
    """Derive/validate operation_id, action_id, idempotency_key."""
    errors: list[str] = []
    warnings: list[str] = []
    if isinstance(envelope, EventEnvelope):
        payload = envelope.model_dump(mode="json")
        event_type = envelope.event_type
    else:
        payload = dict(envelope)
        event_type_raw = payload.get("event_type")
        try:
            event_type = EventType(str(event_type_raw))
        except Exception:  # noqa: BLE001
            event_type = EventType.AGENT_ERROR

    run_id = str(payload.get("run_id") or payload.get("session_id") or "run")
    step_id = payload.get("step_id")
    event_id = str(payload.get("event_id") or str(uuid4()))
    causation_id = str(payload.get("causation_id") or payload.get("parent_event_id") or event_id)
    body = payload.get("payload") if isinstance(payload.get("payload"), dict) else {}

    operation_id = _normalize_text(payload.get("operation_id"))
    if operation_id is None:
        operation_id = _deterministic_operation_id(run_id=run_id, step_id=str(step_id) if step_id else None, event_type=event_type)
        warnings.append("operation_id derived by envelope normalizer")

    action_id = _normalize_text(payload.get("action_id"))
    if action_id is None:
        action_id = _deterministic_action_id(payload=body, event_id=event_id)
        warnings.append("action_id derived by envelope normalizer")

    idempotency_key = _normalize_text(payload.get("idempotency_key"))
    if idempotency_key is None:
        event_key = _normalize_text(payload.get("event_key"))
        idempotency_key = event_key or _deterministic_idempotency_key(
            operation_id=operation_id,
            action_id=action_id,
            causation_id=causation_id,
        )
        warnings.append("idempotency_key derived by envelope normalizer")

    if strict_mode and (not operation_id or not action_id or not idempotency_key):
        errors.append("operation_id/action_id/idempotency_key are required in strict mode")

    if isinstance(envelope, EventEnvelope):
        envelope.operation_id = operation_id
        envelope.action_id = action_id
        envelope.idempotency_key = idempotency_key
    else:
        payload["operation_id"] = operation_id
        payload["action_id"] = action_id
        payload["idempotency_key"] = idempotency_key

    return EnvelopeValidationResult(valid=not errors, errors=errors, warnings=warnings)


def _parse_datetime(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    candidate = str(value).strip()
    if not candidate:
        return None
    return datetime.fromisoformat(candidate.replace("Z", "+00:00")).astimezone(UTC)


def build_envelope(  # noqa: PLR0913
    *,
    event_type: EventType,
    session_id: str,
    trace_id: str,
    payload: dict[str, Any],
    metadata: dict[str, Any] | None = None,
    step_id: str | None = None,
    event_key: str | None = None,
    parent_event_id: str | None = None,
    agent_role: str | None = None,
    model_id: str | None = None,
    schema_version: str = "1.0",
    run_id: str | None = None,
    correlation_id: str | None = None,
    causation_id: str | None = None,
    created_at: datetime | str | None = None,
    producer: str | None = None,
    retry_count: int = 0,
    trace_context: TraceContextModel | BaseModel | dict[str, Any] | None = None,
) -> EventEnvelope:
    """Build a canonical event envelope with deterministic defaults."""

    generated_event_id = str(uuid4())
    resolved_created_at = _parse_datetime(created_at) or datetime.now(UTC)
    context_result = _sanitize_trace_context(trace_context)
    context = context_result.context
    if not _normalize_text(context.traceparent):
        context.traceparent = _build_traceparent(trace_id=trace_id, event_id=generated_event_id)

    resolved_run_id = _normalize_text(run_id) or session_id
    resolved_causation = _normalize_text(causation_id) or _normalize_text(parent_event_id) or generated_event_id
    resolved_operation = _deterministic_operation_id(
        run_id=resolved_run_id,
        step_id=step_id,
        event_type=event_type,
    )
    resolved_action = _deterministic_action_id(payload=payload, event_id=generated_event_id)
    resolved_idempotency = _normalize_text(event_key) or _deterministic_idempotency_key(
        operation_id=resolved_operation,
        action_id=resolved_action,
        causation_id=resolved_causation,
    )

    return EventEnvelope(
        schema_version=schema_version,
        event_id=generated_event_id,
        event_type=event_type,
        produced_at=resolved_created_at,
        created_at=resolved_created_at,
        session_id=session_id,
        trace_id=trace_id,
        run_id=resolved_run_id,
        correlation_id=_normalize_text(correlation_id) or trace_id,
        causation_id=resolved_causation,
        step_id=step_id,
        operation_id=resolved_operation,
        action_id=resolved_action,
        idempotency_key=resolved_idempotency,
        event_key=event_key,
        agent_role=agent_role,
        parent_event_id=parent_event_id,
        model_id=model_id,
        producer=_normalize_text(producer) or "aria.unknown",
        retry_count=max(0, int(retry_count)),
        trace_context=context.model_dump(exclude_none=True),
        payload=payload,
        metadata=dict(metadata or {}),
    )


def inject_trace_context(
    trace_context: TraceContextModel | BaseModel | dict[str, Any] | None,
    *,
    boundary_name: str = "kafka_publish",
    headers: list[tuple[str, bytes]] | None = None,
) -> list[tuple[str, bytes]]:
    """Inject trace context into Kafka headers."""

    merged = list(headers or [])
    sanitized = _sanitize_trace_context(trace_context).context
    policy_result = apply_boundary_policy(sanitized, boundary_name=boundary_name)
    context = policy_result.context
    header_map: dict[str, bytes] = {k: v for k, v in merged}
    if _normalize_text(context.traceparent):
        header_map[_TRACEPARENT_HEADER] = str(context.traceparent).encode("utf-8")
    if _normalize_text(context.tracestate):
        header_map[_TRACESTATE_HEADER] = str(context.tracestate).encode("utf-8")
    if context.baggage:
        baggage_value = ",".join(
            f"{key}={value}"
            for key, value in sorted(context.baggage.items(), key=lambda item: item[0])
        )
        header_map[_BAGGAGE_HEADER] = baggage_value.encode("utf-8")
    return sorted(header_map.items(), key=lambda item: item[0])


def extract_trace_context(
    headers: list[tuple[str, bytes]] | None,
    *,
    boundary_name: str = "kafka_consume",
) -> TraceContextModel:
    """Extract W3C trace context from Kafka headers."""

    if not headers:
        return TraceContextModel()
    mapped: dict[str, str] = {}
    for key, value in headers:
        try:
            mapped[str(key).lower()] = value.decode("utf-8")
        except Exception:  # noqa: BLE001
            continue

    baggage_raw = mapped.get(_BAGGAGE_HEADER, "")
    baggage: dict[str, str] = {}
    for item in baggage_raw.split(","):
        candidate = item.strip()
        if not candidate or "=" not in candidate:
            continue
        b_key, b_value = candidate.split("=", maxsplit=1)
        b_key = b_key.strip()
        b_value = b_value.strip()
        if b_key:
            baggage[b_key] = b_value

    extracted = TraceContextModel(
        traceparent=_normalize_text(mapped.get(_TRACEPARENT_HEADER)),
        tracestate=_normalize_text(mapped.get(_TRACESTATE_HEADER)),
        baggage=baggage,
    )
    sanitized = _sanitize_trace_context(extracted).context
    policy_result = apply_boundary_policy(sanitized, boundary_name=boundary_name)
    return policy_result.context


def validate_envelope(
    envelope: EventEnvelope | dict[str, Any],
    *,
    expected_trace_context: TraceContextModel | None = None,
    strict_mode: bool = True,
    allow_legacy_envelope: bool = False,
) -> EnvelopeValidationResult:
    """Validate canonical envelope fields and trace context integrity."""

    errors: list[str] = []
    warnings: list[str] = []
    payload = (
        envelope.model_dump(mode="json")
        if isinstance(envelope, EventEnvelope)
        else dict(envelope)
    )

    strict_required = (
        "schema_version",
        "event_id",
        "event_type",
        "created_at",
        "session_id",
        "trace_id",
        "run_id",
        "correlation_id",
        "causation_id",
        "operation_id",
        "action_id",
        "idempotency_key",
        "producer",
        "retry_count",
        "trace_context",
        "payload",
    )
    legacy_required = (
        "schema_version",
        "event_id",
        "event_type",
        "session_id",
        "trace_id",
        "payload",
    )
    required = strict_required if strict_mode and not allow_legacy_envelope else legacy_required
    for field in required:
        if field not in payload:
            errors.append(f"Missing required envelope field: {field}")

    created_at_raw = payload.get("created_at")
    if created_at_raw is None and allow_legacy_envelope:
        warnings.append("Legacy envelope missing created_at")
    else:
        try:
            _parse_datetime(created_at_raw)
        except Exception:  # noqa: BLE001
            errors.append("created_at must be RFC3339/ISO-8601 UTC compatible")

    retry_count = payload.get("retry_count")
    if retry_count is None and allow_legacy_envelope:
        warnings.append("Legacy envelope missing retry_count")
    elif not isinstance(retry_count, int) or retry_count < 0:
        errors.append("retry_count must be a non-negative integer")

    producer = _normalize_text(payload.get("producer"))
    if producer is None and allow_legacy_envelope:
        warnings.append("Legacy envelope missing producer")
    elif producer is None:
        errors.append("producer must be a non-empty string")

    trace_context_data = payload.get("trace_context") or {}
    sanitization = _sanitize_trace_context(trace_context_data)
    trace_context = sanitization.context
    traceparent = _normalize_text(trace_context.traceparent)
    if sanitization.invalid_traceparent:
        warnings.extend([f"trace_context sanitization: {reason}" for reason in sanitization.reasons])
        if allow_legacy_envelope:
            warnings.append("Legacy envelope provided invalid trace_context.traceparent; sanitized")
        else:
            errors.append("trace_context.traceparent is not valid W3C traceparent format")
    elif traceparent is None and allow_legacy_envelope:
        warnings.append("Legacy envelope missing trace_context.traceparent")
    elif traceparent is None:
        errors.append("trace_context.traceparent is required")

    if isinstance(envelope, EventEnvelope):
        envelope.trace_context = EventTraceContext.model_validate(
            trace_context.model_dump(mode="json"),
        )
    else:
        payload["trace_context"] = trace_context.model_dump(mode="json", exclude_none=True)

    if expected_trace_context is not None:
        expected_sanitization = _sanitize_trace_context(expected_trace_context)
        expected_traceparent = _normalize_text(expected_sanitization.context.traceparent)
        if expected_traceparent and expected_traceparent != traceparent:
            errors.append("trace_context mismatch between Kafka headers and payload")
        expected_tracestate = _normalize_text(expected_sanitization.context.tracestate)
        actual_tracestate = _normalize_text(trace_context.tracestate)
        if expected_tracestate and expected_tracestate != actual_tracestate:
            warnings.append("tracestate mismatch between Kafka headers and payload")

    normalized = normalize_envelope_identifiers(envelope, strict_mode=strict_mode and not allow_legacy_envelope)
    errors.extend(normalized.errors)
    warnings.extend(normalized.warnings)

    return EnvelopeValidationResult(valid=not errors, errors=errors, warnings=warnings)
