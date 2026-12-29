"""Replay result schema."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ReplayStatus(str, Enum):
    SUCCESS = "success"
    DIVERGED = "diverged"
    PARTIAL = "partial"
    ERROR = "error"


class DivergenceType(str, Enum):
    OBSERVATION = "observation"
    LLM_RESPONSE = "llm_response"
    ACTION = "action"
    RESULT = "result"
    STATE = "state"


class DivergenceInfo(BaseModel):
    step_id: str
    step_index: int
    divergence_type: DivergenceType
    expected: Any = None
    actual: Any = None
    diff: dict[str, Any] | None = None
    message: str = ""
    probable_cause: str | None = None

    def to_display(self) -> str:
        return (
            f"Divergence at step {self.step_index} ({self.step_id}):\n"
            f"  Type: {self.divergence_type.value}\n"
            f"  Expected: {self.expected}\n"
            f"  Actual: {self.actual}\n"
            f"  Cause: {self.probable_cause or 'Unknown'}"
        )


class ReplayStepResult(BaseModel):
    step_id: str
    step_index: int
    executed: bool
    duration_ms: int = 0
    matched: bool = True
    divergence: DivergenceInfo | None = None
    counterfactual_applied: bool = False
    counterfactual_label: str | None = None


class CounterfactualResult(BaseModel):
    label: str
    target_step_id: str
    original_outcome: Any = None
    counterfactual_outcome: Any = None
    affected_steps: list[str] = Field(default_factory=list)
    final_outcome_changed: bool = False
    analysis: str = ""


class ReplayResult(BaseModel):
    replay_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    status: ReplayStatus
    message: str | None = None

    total_steps: int
    steps_executed: int = 0
    steps_matched: int = 0
    step_results: list[ReplayStepResult] = Field(default_factory=list)

    first_divergence: DivergenceInfo | None = None
    all_divergences: list[DivergenceInfo] = Field(default_factory=list)

    counterfactual_results: list[CounterfactualResult] = Field(default_factory=list)

    total_duration_ms: int = 0
    replay_trace_id: str | None = None

    @property
    def success(self) -> bool:
        return self.status == ReplayStatus.SUCCESS

    @property
    def match_rate(self) -> float:
        if self.steps_executed == 0:
            return 0.0
        return self.steps_matched / self.steps_executed

    def to_summary(self) -> dict[str, Any]:
        return {
            "replay_id": self.replay_id,
            "trace_id": self.trace_id,
            "status": self.status.value,
            "steps": f"{self.steps_matched}/{self.steps_executed}/{self.total_steps}",
            "match_rate": f"{self.match_rate:.1%}",
            "first_divergence": self.first_divergence.to_display() if self.first_divergence else None,
            "duration_ms": self.total_duration_ms,
            "counterfactuals": len(self.counterfactual_results),
        }
