"""Why NOT? response schema — structured explanations."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ReasonType(str, Enum):
    TRUST = "trust"
    SAFETY = "safety"
    UIREF = "uiref"
    PRECONDITION = "precondition"
    TIMEOUT = "timeout"
    RESOURCE = "resource"
    POLICY = "policy"
    SKILL = "skill"
    ENVIRONMENT = "environment"
    USER = "user"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


_SEVERITY_ORDER = {Severity.INFO: 0, Severity.WARNING: 1, Severity.ERROR: 2, Severity.CRITICAL: 3}


class NotReason(BaseModel):
    """Single reason an action was not executed."""

    reason_type: ReasonType
    severity: Severity = Severity.WARNING
    message: str
    code: str | None = None
    component: str
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def __str__(self) -> str:
        return f"[{self.reason_type.value}] {self.message}"


class Suggestion(BaseModel):
    """Actionable suggestion for resolving a NOT reason."""

    action: str
    description: str
    priority: int = 1
    auto_applicable: bool = False


class WhyNotResponse(BaseModel):
    """Complete Why NOT? response."""

    response_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    action: str
    intent_id: str | None = None
    trace_id: str | None = None
    step_id: str | None = None

    status: str  # NOT_EXECUTED, PARTIALLY_EXECUTED, BLOCKED

    reasons: list[NotReason] = Field(default_factory=list)
    suggestions: list[Suggestion] = Field(default_factory=list)

    primary_reason: NotReason | None = None
    summary: str | None = None

    def add_reason(self, reason: NotReason) -> None:
        self.reasons.append(reason)
        if self.primary_reason is None or _SEVERITY_ORDER.get(reason.severity, 0) > _SEVERITY_ORDER.get(self.primary_reason.severity, 0):
            self.primary_reason = reason

    def add_suggestion(self, suggestion: Suggestion) -> None:
        self.suggestions.append(suggestion)
        self.suggestions.sort(key=lambda s: s.priority)

    def generate_summary(self) -> str:
        if not self.reasons:
            self.summary = f"Action '{self.action}' was not executed (no specific reasons recorded)"
        elif len(self.reasons) == 1:
            self.summary = f"Action '{self.action}' was not executed: {self.primary_reason.message}"  # type: ignore[union-attr]
        else:
            self.summary = (
                f"Action '{self.action}' was not executed due to {len(self.reasons)} reasons. "
                f"Primary: {self.primary_reason.message}"  # type: ignore[union-attr]
            )
        return self.summary

    def to_display_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "status": self.status,
            "summary": self.summary or self.generate_summary(),
            "reason_count": len(self.reasons),
            "primary_reason": {
                "type": self.primary_reason.reason_type.value,
                "message": self.primary_reason.message,
                "severity": self.primary_reason.severity.value,
            } if self.primary_reason else None,
            "all_reasons": [
                {
                    "type": r.reason_type.value,
                    "message": r.message,
                    "severity": r.severity.value,
                    "component": r.component,
                }
                for r in self.reasons
            ],
            "suggestions": [
                {"action": s.action, "description": s.description, "auto_applicable": s.auto_applicable}
                for s in self.suggestions
            ],
        }
