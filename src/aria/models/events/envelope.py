"""Event envelope and types for ARIA."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EventType(str, Enum):
    """Canonical event types for ARIA."""

    AGENT_COMMAND = "agent.command"
    AGENT_PLAN = "agent.plan"
    BRAIN_PLAN_CREATED = "brain.plan.created"
    BRAIN_STEP_STARTED = "brain.step.started"
    BRAIN_STEP_COMPLETED = "brain.step.completed"
    HAND_EXECUTION = "hand.execution"
    HAND_EXECUTION_STARTED = "hand.execution.started"
    HAND_EXECUTION_COMPLETED = "hand.execution.completed"
    HAND_EXECUTION_FAILED = "hand.execution.failed"
    HAND_OBSERVATION = "hand.observation"
    EYE_PERCEPTION = "eye.perception"
    EYE_PERCEPTION_COMPLETED = "eye.perception.completed"
    HUMAN_ACTION = "human.action"
    HUMAN_ACTION_RECEIVED = "human.action.received"
    HUMAN_CORRECTION_RECEIVED = "human.correction.received"
    HUMAN_FEEDBACK_RECEIVED = "human.feedback.received"
    HITL_EXPIRED = "hitl.expired"
    LEARNING_ARTIFACT = "learning.artifact"
    AGENT_ERROR = "agent.error"
    ASSISTANT_MESSAGE = "assistant.message"
    SESSION_STARTED = "session.started"
    SESSION_ENDED = "session.ended"


def _hex_digest(value: str, *, size: int) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:size]


def _traceparent_from_ids(*, trace_id: str, event_id: str) -> str:
    return f"00-{_hex_digest(trace_id, size=32)}-{_hex_digest(event_id, size=16)}-01"


class TraceContext(BaseModel):
    """Trace context persisted in envelope payload."""

    model_config = ConfigDict(extra="forbid")

    traceparent: str | None = None
    tracestate: str | None = None
    baggage: dict[str, str] = Field(default_factory=dict)


class EventEnvelope(BaseModel):
    """Base envelope for all ARIA events."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default="1.0", description="Event schema version.")
    event_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique event id.")
    event_type: EventType = Field(description="Event type identifier.")
    produced_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp when the event was produced.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Canonical RFC3339 UTC timestamp.",
    )
    session_id: str = Field(description="Session correlation id.")
    trace_id: str = Field(description="Trace correlation id.")
    run_id: str | None = Field(default=None, description="Run correlation id.")
    correlation_id: str | None = Field(default=None, description="Cross-service correlation id.")
    causation_id: str | None = Field(default=None, description="Causation chain id.")
    step_id: str | None = Field(default=None, description="Optional plan step id.")
    operation_id: str | None = Field(default=None, description="Deterministic logical operation id.")
    action_id: str | None = Field(default=None, description="Deterministic logical action id.")
    idempotency_key: str | None = Field(default=None, description="Idempotency key for effectful processing.")
    event_key: str | None = Field(default=None, description="Idempotency key for event consumers.")
    agent_role: str | None = Field(default=None, description="Event producer role (planner/tool/teacher/judge).")
    parent_event_id: str | None = Field(
        default=None,
        description="Parent event id for chaining.",
    )
    model_id: str | None = Field(default=None, description="Optional model identifier.")
    producer: str = Field(default="aria.unknown", description="Producer service/module identifier.")
    retry_count: int = Field(default=0, ge=0, description="Producer retry count when event was emitted.")
    trace_context: TraceContext = Field(default_factory=TraceContext)
    payload: dict[str, Any] = Field(description="Event payload.")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Event metadata.")

    @field_validator("produced_at", "created_at")
    @classmethod
    def _ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def _apply_contract_defaults(self) -> EventEnvelope:
        if not self.run_id:
            self.run_id = self.session_id
        if not self.correlation_id:
            self.correlation_id = self.trace_id
        if not self.causation_id:
            self.causation_id = self.parent_event_id or self.event_id
        if not self.operation_id:
            op_seed = f"{self.run_id or self.session_id}:{self.step_id or 'step'}:{self.event_type.value}"
            self.operation_id = f"op_{_hex_digest(op_seed, size=24)}"
        if not self.action_id:
            payload = self.payload if isinstance(self.payload, dict) else {}
            candidate = payload.get("action_id") or payload.get("call_id") or payload.get("request_id") or self.event_id
            self.action_id = str(candidate)
        if not self.idempotency_key:
            idmp_seed = f"{self.operation_id}:{self.action_id}:{self.causation_id or self.event_id}"
            self.idempotency_key = f"idmp_{_hex_digest(idmp_seed, size=32)}"
        if not self.producer.strip():
            self.producer = "aria.unknown"

        # Keep backward compatibility: produced_at and created_at remain synchronized.
        if self.created_at is None:
            self.created_at = self.produced_at
        if self.produced_at is None:
            self.produced_at = self.created_at

        if not self.trace_context.traceparent:
            self.trace_context.traceparent = _traceparent_from_ids(
                trace_id=self.trace_id,
                event_id=self.event_id,
            )
        return self

    def to_kafka_message(self) -> bytes:
        """Serialize event to UTF-8 bytes."""
        return self.model_dump_json().encode("utf-8")

    @classmethod
    def from_kafka_message(cls, data: bytes) -> EventEnvelope:
        """Deserialize event from UTF-8 bytes."""
        return cls.model_validate_json(data)
