"""Hand event payloads for execution and observation."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ExecutionError(BaseModel):
    """Error information for failed executions."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(description="Machine-readable error code.")
    message: str | None = Field(default=None, description="Human-readable error message.")
    recoverable: bool = Field(description="Whether the error is recoverable.")


class ActionResult(BaseModel):
    """Result metadata for a capability execution."""

    model_config = ConfigDict(extra="forbid")

    success: bool = Field(description="Execution success flag.")
    error: ExecutionError | None = Field(default=None, description="Error details if failed.")
    duration_ms: int | None = Field(default=None, description="Execution duration in ms.")
    observation_ref: str | None = Field(
        default=None, description="Reference to observation artifact.",
    )


class HandExecutionPayload(ActionResult):
    """Payload for hand.execution events."""

    execution_id: str = Field(description="Execution identifier.")
    capability: str = Field(description="Capability name.")
    tool_id: str = Field(description="Tool/adapter identifier.")


class HandObservationPayload(BaseModel):
    """Payload for hand.observation events."""

    model_config = ConfigDict(extra="forbid")

    execution_id: str = Field(description="Execution identifier for join.")
    url: str | None = None
    domain: str | None = None
    page_signature: str | None = None
    screenshot_ref: str | None = None
    dom_snapshot_ref: str | None = None
    blockers: list[str] = Field(default_factory=list)
    visible_ui_refs: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
