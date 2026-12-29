"""Execution trace schema for deterministic replay."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class TraceVersion(str, Enum):
    V1 = "1.0"
    V2 = "2.0"


class StepOutcome(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"
    BLOCKED_BY_POLICY = "blocked_by_policy"
    BLOCKED_BY_SAFETY = "blocked_by_safety"
    REQUIRES_HUMAN = "requires_human"


class ObservationSnapshot(BaseModel):
    """Snapshot of observations at a point in time."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    screenshot_ref: str | None = None
    screenshot_hash: str | None = None

    page_url: str | None = None
    page_title: str | None = None
    dom_snapshot_ref: str | None = None

    detected_elements: list[dict[str, Any]] = Field(default_factory=list)
    focused_element: dict[str, Any] | None = None

    active_window_title: str | None = None
    active_window_handle: int | None = None
    screen_resolution: tuple[int, int] | None = None

    memory_context: dict[str, Any] | None = None
    relevant_skills: list[str] = Field(default_factory=list)
    relevant_policies: list[str] = Field(default_factory=list)


class StepInput(BaseModel):
    """Inputs to a step execution."""

    capability: str
    parameters: dict[str, Any] = Field(default_factory=dict)

    observation: ObservationSnapshot | None = None
    trust_level: str | None = None
    confidence: float | None = None

    alternatives_considered: list[dict[str, Any]] = Field(default_factory=list)
    selection_reason: str | None = None


class StepOutput(BaseModel):
    """Outputs from a step execution."""

    outcome: StepOutcome
    result_data: dict[str, Any] | None = None
    error: str | None = None
    error_type: str | None = None

    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    duration_ms: int = 0

    post_observation: ObservationSnapshot | None = None

    ui_changes_detected: list[dict[str, Any]] = Field(default_factory=list)
    state_changes: dict[str, Any] = Field(default_factory=dict)


class StepRecord(BaseModel):
    """Complete record of a single step execution."""

    step_id: str = Field(default_factory=lambda: str(uuid4()))
    step_index: int = 0

    input: StepInput
    output: StepOutput

    retry_count: int = 0
    was_human_involved: bool = False
    human_feedback: str | None = None


class ExecutionTrace(BaseModel):
    """Complete, immutable execution trace for a task."""

    trace_id: str = Field(default_factory=lambda: str(uuid4()))
    schema_version: TraceVersion = TraceVersion.V2

    task_id: str
    goal: str
    domain: str

    session_id: str
    user_id: str
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None

    steps: list[StepRecord] = Field(default_factory=list)

    final_outcome: StepOutcome | None = None
    final_error: str | None = None

    total_duration_ms: int | None = None
    step_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    human_intervention_count: int = 0

    skills_used: list[str] = Field(default_factory=list)
    policies_applied: list[str] = Field(default_factory=list)
    new_skill_extracted: str | None = None

    content_hash: str | None = None

    def add_step(self, step: StepRecord) -> None:
        step.step_index = len(self.steps)
        self.steps.append(step)
        self.step_count = len(self.steps)
        if step.output.outcome == StepOutcome.SUCCESS:
            self.success_count += 1
        elif step.output.outcome == StepOutcome.FAILED:
            self.failure_count += 1
        if step.was_human_involved:
            self.human_intervention_count += 1

    def complete(self, outcome: StepOutcome, error: str | None = None) -> None:
        self.completed_at = datetime.now(UTC)
        self.final_outcome = outcome
        self.final_error = error
        if self.started_at and self.completed_at:
            self.total_duration_ms = int(
                (self.completed_at - self.started_at).total_seconds() * 1000,
            )
        content = self.model_dump(exclude={"content_hash"})
        raw = json.dumps(content, sort_keys=True, default=str)
        self.content_hash = hashlib.sha256(raw.encode()).hexdigest()

    def get_failed_steps(self) -> list[StepRecord]:
        return [s for s in self.steps if s.output.outcome == StepOutcome.FAILED]

    def get_step_by_capability(self, capability: str) -> list[StepRecord]:
        return [s for s in self.steps if s.input.capability == capability]


class ReplayConfiguration(BaseModel):
    """Configuration for replaying a trace."""

    mode: Literal["exact", "adaptive", "counterfactual"] = "exact"

    skip_steps: list[int] = Field(default_factory=list)
    stop_at_step: int | None = None
    pause_on_failure: bool = True

    parameter_overrides: dict[int, dict[str, Any]] = Field(default_factory=dict)
    trust_level_override: str | None = None

    speed_multiplier: float = 1.0
    max_timeout_ms: int = 300_000

    use_recorded_observations: bool = True
    enable_learning: bool = False
