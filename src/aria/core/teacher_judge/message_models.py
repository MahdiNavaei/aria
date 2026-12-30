"""Contract-first message models for Teacher-Judge Kafka loop."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal, TypeAlias
from uuid import uuid4

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator

_PII_PATTERNS = (
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    re.compile(r"\b(?:token|password|secret|api_key)\b", re.IGNORECASE),
)
_MAX_TASK_SUMMARY_LINES = 2


def _assert_no_pii(value: str, *, field_name: str) -> str:
    for pattern in _PII_PATTERNS:
        if pattern.search(value or ""):
            msg = f"PII-like content is not allowed in field '{field_name}'"
            raise ValueError(msg)
    return value


class Severity(StrEnum):
    """Supported severity levels."""

    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class CritiqueVerdict(StrEnum):
    """Teacher verdict values."""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    UNSAFE = "unsafe"
    UNCERTAIN = "uncertain"


class CritiqueErrorType(StrEnum):
    """Teacher critique error taxonomy."""

    REASONING = "reasoning"
    TOOL_USE = "tool-use"
    ASSUMPTION = "assumption"
    POLICY = "policy"
    HALLUCINATION = "hallucination"
    UX = "UX"


class RequestedDecision(StrEnum):
    """Judge request decision type."""

    APPROVE_PATCH = "approve_patch"
    APPROVE_ACTION = "approve_action"
    APPROVE_MEMORY_ONLY = "approve_memory_only"


class BaseMessage(BaseModel):
    """Required common fields across all schemas."""

    schema_version: str = "1.0"
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    trace_id: str
    run_id: str
    step_id: str
    agent_id: str
    user_id_hash: str
    tenant_id: str = "default"
    trace_context: dict[str, Any] = Field(default_factory=dict)
    operation_id: str | None = None
    action_id: str | None = None
    idempotency_key: str | None = None

    @model_validator(mode="after")
    def _ensure_deterministic_ids(self) -> BaseMessage:
        traceparent = str(self.trace_context.get("traceparent") or "").strip()
        if not traceparent and self.trace_id:
            trace_hex = hashlib.sha256(self.trace_id.encode("utf-8")).hexdigest()[:32]
            parent_hex = hashlib.sha256(self.event_id.encode("utf-8")).hexdigest()[:16]
            self.trace_context["traceparent"] = f"00-{trace_hex}-{parent_hex}-01"
        if self.operation_id is None or not str(self.operation_id).strip():
            seed = f"{self.run_id}:{self.step_id}:{self.agent_id}"
            self.operation_id = f"op_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:24]}"
        if self.action_id is None or not str(self.action_id).strip():
            self.action_id = f"act_{hashlib.sha256(self.event_id.encode('utf-8')).hexdigest()[:16]}"
        if self.idempotency_key is None or not str(self.idempotency_key).strip():
            seed = f"{self.operation_id}:{self.action_id}:{self.user_id_hash}:{self.tenant_id}"
            self.idempotency_key = f"idmp_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:32]}"
        return self


class TeacherToolContext(BaseModel):
    """Minimal tool context in privacy-safe form."""

    available_tools: list[str] = Field(default_factory=list)
    permissions: dict[str, Any] = Field(default_factory=dict)
    mcp_list: list[str] = Field(default_factory=list)
    trust_scores: dict[str, str] = Field(default_factory=dict)


class TeacherRecentStep(BaseModel):
    """Digest of a recent run step."""

    step_id: str
    summary: str
    status: str

    @field_validator("summary")
    @classmethod
    def _summary_no_pii(cls, value: str) -> str:
        return _assert_no_pii(value, field_name="summary")


class TeacherConstraints(BaseModel):
    """Execution constraints sent to Teacher."""

    max_steps: int = Field(ge=1)
    max_time_seconds: int = Field(ge=1)
    allowed_domains: list[str] = Field(default_factory=list)
    confirmation_mode: str
    budget: dict[str, Any] = Field(default_factory=dict)


class TeacherRequestMessage(BaseMessage):
    """Teacher request schema (privacy-safe digest only)."""

    trigger: str
    severity: Severity
    task_summary: str
    current_plan: str
    tool_context: TeacherToolContext
    recent_steps_digest: list[TeacherRecentStep] = Field(min_length=5, max_length=10)
    constraints: TeacherConstraints
    expected_output_format: str

    @field_validator("task_summary")
    @classmethod
    def _task_summary_guardrails(cls, value: str) -> str:
        _assert_no_pii(value, field_name="task_summary")
        if len(value.splitlines()) > _MAX_TASK_SUMMARY_LINES:
            msg = "task_summary must be one or two lines"
            raise ValueError(msg)
        return value

    @field_validator("current_plan", "expected_output_format")
    @classmethod
    def _no_raw_pii(cls, value: str, info: ValidationInfo) -> str:
        return _assert_no_pii(value, field_name=str(info.field_name))

    @field_validator("expected_output_format")
    @classmethod
    def _enforce_expected_schema(cls, value: str) -> str:
        if "TeacherCritiqueMessage" not in value:
            msg = "expected_output_format must reference TeacherCritiqueMessage schema"
            raise ValueError(msg)
        return value


class TeacherCritiqueMessage(BaseMessage):
    """Teacher critique schema with Why/Why-not fields."""

    verdict: CritiqueVerdict
    error_type: CritiqueErrorType
    evidence_refs: list[str] = Field(min_length=1)
    counterfactual_plan: str
    policy_rule_candidate: dict[str, Any]
    memory_note_candidate: dict[str, Any]
    risk_assessment: dict[str, Any]
    confidence: float = Field(ge=0.0, le=1.0)
    cost_estimate: dict[str, Any]
    missed_alternatives: list[str] = Field(default_factory=list)
    why_not_explanations: dict[str, str] = Field(default_factory=dict)
    what_would_change: dict[str, str] = Field(default_factory=dict)

    @field_validator("counterfactual_plan")
    @classmethod
    def _counterfactual_no_pii(cls, value: str) -> str:
        return _assert_no_pii(value, field_name="counterfactual_plan")


class JudgeRequestMessage(BaseMessage):
    """Judge request schema."""

    critique_ref: str
    decision_context_digest: str
    requested_decision: RequestedDecision

    @field_validator("decision_context_digest")
    @classmethod
    def _decision_context_no_pii(cls, value: str) -> str:
        return _assert_no_pii(value, field_name="decision_context_digest")


class JudgeVerdictMessage(BaseMessage):
    """Judge verdict schema."""

    accept: bool = Field(strict=True)
    score: int = Field(ge=0, le=100, strict=True)
    risk: Literal["low", "med", "high"]
    reason_codes: list[str] = Field(default_factory=list)
    required_changes: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


MessageModel: TypeAlias = type[BaseMessage]

MESSAGE_MODEL_REGISTRY: dict[str, MessageModel] = {
    "teacher_request": TeacherRequestMessage,
    "teacher_critique": TeacherCritiqueMessage,
    "judge_request": JudgeRequestMessage,
    "judge_verdict": JudgeVerdictMessage,
}


def validate_message(message_type: str, payload: dict[str, Any]) -> BaseMessage:
    """Validate payload against a registered schema."""
    normalized = str(message_type or "").strip().lower()
    model = MESSAGE_MODEL_REGISTRY.get(normalized)
    if model is None:
        msg = f"Unknown message_type '{message_type}'"
        raise ValueError(msg)
    return model.model_validate(payload)


def json_schema_for(message_type: str) -> dict[str, Any]:
    """Return JSON schema definition for a message type."""
    normalized = str(message_type or "").strip().lower()
    model = MESSAGE_MODEL_REGISTRY.get(normalized)
    if model is None:
        msg = f"Unknown message_type '{message_type}'"
        raise ValueError(msg)
    return model.model_json_schema()
