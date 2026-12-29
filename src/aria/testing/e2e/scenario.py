"""E2E scenario schema and YAML loading helpers."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, model_validator


class BehaviorType(str, Enum):
    """Types of expected behavior during an E2E scenario."""

    TRUST_CONSTRAINT = "trust_constraint"
    ETAC_ROUTING = "etac_routing"
    ACTION_EXECUTED = "action_executed"
    HITL_TRIGGERED = "hitl_triggered"
    LEARNING_PROPOSED = "learning_proposed"
    FAILURE_RECORDED = "failure_recorded"


class ExpectedBehavior(BaseModel):
    """One expected behavior that must be verified during execution."""

    behavior_type: BehaviorType
    description: str
    check_key: str
    expected_value: Any = None
    at_step: int | None = None
    at_end: bool = False
    must_occur: bool = True
    allow_multiple: bool = False


class ScenarioStep(BaseModel):
    """A single executable step in an E2E scenario."""

    step_index: int
    step_type: str
    user_message: str | None = None
    event_type: str | None = None
    event_data: dict[str, Any] | None = None
    wait_for: str | None = None
    timeout_seconds: int = 30
    assertion: str | None = None
    expected_value: Any = None
    expected_behaviors: list[ExpectedBehavior] = Field(default_factory=list)


class E2EScenario(BaseModel):
    """Complete E2E scenario definition."""

    id: str
    name: str
    domain: str
    tags: list[str] = Field(default_factory=list)
    setup: dict[str, Any] = Field(default_factory=dict)
    steps: list[ScenarioStep]
    expected_outcome: dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = 300
    continue_on_step_failure: bool = False

    @model_validator(mode="after")
    def _sort_steps(self) -> E2EScenario:
        self.steps = sorted(self.steps, key=lambda step: step.step_index)
        return self

    @classmethod
    def from_yaml(cls, path: str | Path) -> E2EScenario:
        """Load an E2E scenario from a YAML file."""
        file_path = Path(path)
        data = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)
