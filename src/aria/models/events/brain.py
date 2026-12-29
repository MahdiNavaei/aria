"""Brain and agent-level event payloads."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AgentCommandPayload(BaseModel):
    """Payload for agent.command events."""

    model_config = ConfigDict(extra="forbid")

    command: Literal["start", "pause", "resume", "stop"] = Field(
        description="Command to control agent execution.",
    )
    goal: str | None = Field(default=None, description="Goal for start command.")
    reason: str | None = Field(default=None, description="Optional reason for the command.")

    @model_validator(mode="after")
    def _validate_goal(self) -> AgentCommandPayload:
        if self.command == "start" and not self.goal:
            msg = "goal is required when command is 'start'"
            raise ValueError(msg)
        return self


class PlanStep(BaseModel):
    """Single step in an agent plan."""

    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(description="Step identifier.")
    capability: str = Field(description="Capability to execute.")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Step parameters.")


class AgentPlanPayload(BaseModel):
    """Payload for agent.plan events."""

    model_config = ConfigDict(extra="forbid")

    plan_id: str = Field(description="Plan identifier.")
    steps: list[PlanStep] = Field(description="Ordered list of plan steps.")


class BrainPlanCreatedPayload(AgentPlanPayload):
    """Alias payload for legacy brain.plan.created events."""


class BrainStepPayload(BaseModel):
    """Payload for brain step lifecycle events (optional)."""

    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(description="Step identifier.")
    status: Literal["started", "completed"] = Field(description="Step status.")
    action: str | None = Field(default=None, description="Optional action description.")


class AgentErrorPayload(BaseModel):
    """Payload for agent.error events."""

    model_config = ConfigDict(extra="forbid")

    severity: Literal["info", "warning", "error", "fatal"]
    code: str
    message: str
    context: dict[str, Any] = Field(default_factory=dict)


class SessionLifecyclePayload(BaseModel):
    """Payload for session lifecycle events."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["started", "ended"]
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    reason: str | None = None
