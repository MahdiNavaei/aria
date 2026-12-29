"""Policy wall decision models."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class PolicyDecision(str, Enum):
    """Canonical policy outcomes."""

    ALLOW = "allow"
    DENY = "deny"
    ASK_USER = "ask_user"
    REQUIRE_JUDGE = "require_judge"
    REQUIRE_CONFIRMATION = "require_confirmation"
    QUARANTINE = "quarantine"


class PolicyEvaluation(BaseModel):
    """Deterministic policy evaluation result."""

    decision: PolicyDecision
    reason_code: str
    remediation_hint: str
    evidence_refs: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)

    @property
    def allowed(self) -> bool:
        return self.decision == PolicyDecision.ALLOW


class InputPolicyRequest(BaseModel):
    """Normalized input-firewall request."""

    source: str = "eye"
    payload: dict[str, Any] = Field(default_factory=dict)
    requested_tool: str | None = None
    requested_mcp_server: str | None = None


class ActionPolicyRequest(BaseModel):
    """Normalized action-firewall request."""

    capability: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    runtime_url: str | None = None
    requires_confirmation: bool = False

