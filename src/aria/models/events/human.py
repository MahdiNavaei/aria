"""Human interaction event payloads."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class HumanActionPayload(BaseModel):
    """Payload for human.action events."""

    model_config = ConfigDict(extra="forbid")

    action_type: Literal[
        "click",
        "type",
        "scroll",
        "drag",
        "key_press",
        "approve",
        "reject",
    ]
    semantic_label: str | None = None
    coordinates: dict[str, Any] | None = None
    text: str | None = None
    screenshot_ref: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_required_fields(self) -> HumanActionPayload:
        if not (self.semantic_label or self.coordinates or self.screenshot_ref or self.text):
            msg = "At least one of semantic_label, coordinates, text, or screenshot_ref is required"
            raise ValueError(msg)
        return self


class HumanFeedbackPayload(BaseModel):
    """Payload for human.feedback events."""

    model_config = ConfigDict(extra="forbid")

    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HumanCorrectionPayload(BaseModel):
    """Payload for human.correction events."""

    model_config = ConfigDict(extra="forbid")

    original_action_ref: str | None = None
    corrected_action: HumanActionPayload | None = None
    reason: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
