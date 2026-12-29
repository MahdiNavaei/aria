"""
Outcome Taxonomy for ARIA.

4-layer model: Action -> Output -> Outcome -> Impact.
Only Outcomes and Impacts define success.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class OutcomeLayer(str, Enum):
    ACTION = "action"
    OUTPUT = "output"
    OUTCOME = "outcome"
    IMPACT = "impact"


class ActionRecord(BaseModel):
    action_id: str = Field(default_factory=lambda: str(uuid4()))
    action_type: str
    timestamp: datetime = Field(default_factory=_utcnow_naive)
    task_id: str
    capability_used: str
    completed: bool = False
    error: str | None = None


class OutputRecord(BaseModel):
    output_id: str = Field(default_factory=lambda: str(uuid4()))
    action_id: str
    output_type: str
    timestamp: datetime = Field(default_factory=_utcnow_naive)
    quantity: int = 1
    details: dict[str, Any] = Field(default_factory=dict)


class OutcomeRecord(BaseModel):
    outcome_id: str = Field(default_factory=lambda: str(uuid4()))
    output_ids: list[str] = Field(default_factory=list)
    outcome_type: str
    timestamp: datetime = Field(default_factory=_utcnow_naive)
    positive: bool = False
    attributed_to: str | None = None
    attribution_confidence: float = 0.5
    details: dict[str, Any] = Field(default_factory=dict)


class ImpactRecord(BaseModel):
    impact_id: str = Field(default_factory=lambda: str(uuid4()))
    outcome_ids: list[str] = Field(default_factory=list)
    impact_type: str
    timestamp: datetime = Field(default_factory=_utcnow_naive)
    monetary_value: float | None = None
    time_saved_minutes: int | None = None
    significance: str = "medium"
    user_confirmed: bool = False
    details: dict[str, Any] = Field(default_factory=dict)


class OutcomeTaxonomyTracker:
    """Tracks the full hierarchy of outcomes."""

    def __init__(self) -> None:
        self._actions: dict[str, ActionRecord] = {}
        self._outputs: dict[str, OutputRecord] = {}
        self._outcomes: dict[str, OutcomeRecord] = {}
        self._impacts: dict[str, ImpactRecord] = {}

    def record_action(self, action_type: str, task_id: str, capability_used: str, completed: bool = False, error: str | None = None) -> ActionRecord:
        action = ActionRecord(action_type=action_type, task_id=task_id, capability_used=capability_used, completed=completed, error=error)
        self._actions[action.action_id] = action
        return action

    def record_output(self, action_id: str, output_type: str, quantity: int = 1, **details: Any) -> OutputRecord:
        output = OutputRecord(action_id=action_id, output_type=output_type, quantity=quantity, details=details)
        self._outputs[output.output_id] = output
        return output

    def record_outcome(self, output_ids: list[str], outcome_type: str, positive: bool, attributed_to: str | None = None, **details: Any) -> OutcomeRecord:
        outcome = OutcomeRecord(output_ids=output_ids, outcome_type=outcome_type, positive=positive, attributed_to=attributed_to, details=details)
        self._outcomes[outcome.outcome_id] = outcome
        return outcome

    def record_impact(self, outcome_ids: list[str], impact_type: str, monetary_value: float | None = None, time_saved_minutes: int | None = None, significance: str = "medium", **details: Any) -> ImpactRecord:
        impact = ImpactRecord(outcome_ids=outcome_ids, impact_type=impact_type, monetary_value=monetary_value, time_saved_minutes=time_saved_minutes, significance=significance, details=details)
        self._impacts[impact.impact_id] = impact
        return impact

    def get_value_summary(self) -> dict[str, Any]:
        total_actions = len(self._actions)
        completed = sum(1 for a in self._actions.values() if a.completed)
        total_outputs = sum(o.quantity for o in self._outputs.values())
        positive = sum(1 for o in self._outcomes.values() if o.positive)
        total_outcomes = len(self._outcomes)
        total_monetary = sum(i.monetary_value for i in self._impacts.values() if i.monetary_value)
        total_time = sum(i.time_saved_minutes for i in self._impacts.values() if i.time_saved_minutes)

        return {
            "actions": {"total": total_actions, "completed": completed, "success_rate": completed / total_actions if total_actions else 0},
            "outputs": {"total": total_outputs},
            "outcomes": {"total": total_outcomes, "positive": positive, "positive_rate": positive / total_outcomes if total_outcomes else 0},
            "impacts": {"total": len(self._impacts), "monetary_value": total_monetary, "time_saved_minutes": total_time, "time_saved_hours": round(total_time / 60, 1) if total_time else 0},
        }

    def get_attribution_chain(self, impact_id: str) -> dict[str, Any]:
        impact = self._impacts.get(impact_id)
        if not impact:
            return {}
        chain: dict[str, Any] = {"impact": impact_id, "outcomes": impact.outcome_ids, "outputs": [], "actions": []}
        for oid in impact.outcome_ids:
            outcome = self._outcomes.get(oid)
            if outcome:
                chain["outputs"].extend(outcome.output_ids)
        for out_id in chain["outputs"]:
            output = self._outputs.get(out_id)
            if output:
                chain["actions"].append(output.action_id)
        return chain
