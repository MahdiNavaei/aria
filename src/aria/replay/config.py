"""Replay configuration models."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ReplayMode(str, Enum):
    EXACT = "exact"
    TOLERANT = "tolerant"
    COUNTERFACTUAL = "counterfactual"


class StepFilter(BaseModel):
    start_step: int | None = None
    end_step: int | None = None
    skip_steps: list[str] = Field(default_factory=list)
    step_types: list[str] = Field(default_factory=list)  # Filter by capability type


class CounterfactualConfig(BaseModel):
    target_step_id: str
    modification_type: str  # observation, action_result
    new_value: Any = None
    label: str | None = None


class MockConfig(BaseModel):
    mock_llm: bool = True
    mock_ui: bool = True
    mock_time: bool = True
    mock_random: bool = True
    mock_network: bool = False  # Mock network calls for offline replay


class ComparisonConfig(BaseModel):
    strict_observation_match: bool = False
    strict_action_match: bool = True
    ignore_timestamps: bool = True
    ignore_ids: bool = True


class ReplayConfiguration(BaseModel):
    trace_id: str
    mode: ReplayMode = ReplayMode.EXACT
    step_filter: StepFilter = Field(default_factory=StepFilter)
    mock_config: MockConfig = Field(default_factory=MockConfig)
    comparison_config: ComparisonConfig = Field(default_factory=ComparisonConfig)
    counterfactuals: list[CounterfactualConfig] = Field(default_factory=list)
    stop_on_divergence: bool = True
    timeout_per_step_ms: int = 5000
    record_replay_trace: bool = True
