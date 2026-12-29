"""Eye event payloads for perception."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BoundingBox(BaseModel):
    """Bounding box for a detected UI element."""

    model_config = ConfigDict(extra="forbid")

    x: float
    y: float
    width: float
    height: float

    @field_validator("width", "height")
    @classmethod
    def _non_negative(cls, value: float) -> float:
        if value < 0:
            msg = "width and height must be non-negative"
            raise ValueError(msg)
        return value


class EyeProposal(BaseModel):
    """Proposal for a detected UI element."""

    model_config = ConfigDict(extra="forbid")

    semantic_label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox | None = None
    ui_ref_patch: dict[str, Any] | None = None


class EyePerceptionPayload(BaseModel):
    """Payload for eye.perception events."""

    model_config = ConfigDict(extra="forbid")

    screenshot_ref: str
    proposals: list[EyeProposal] = Field(default_factory=list)
