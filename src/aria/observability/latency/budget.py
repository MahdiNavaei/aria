"""Latency budget models."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class BudgetDecision(str, Enum):
    """Decision when budget state changes."""

    CONTINUE = "continue"
    REDUCE_REMAINING = "reduce"
    EXTEND = "extend"
    ASK_HUMAN = "ask_human"
    ABORT = "abort"
    SKIP_STEP = "skip_step"


class BudgetStatus(str, Enum):
    """Budget consumption status."""

    HEALTHY = "healthy"      # < 70 %
    WARNING = "warning"      # 70-90 %
    CRITICAL = "critical"    # 90-100 %
    EXCEEDED = "exceeded"    # > 100 %


class StepBudget(BaseModel):
    """Budget for a single execution step."""

    step_id: str
    step_name: str
    capability: str

    budget_ms: int
    started_at: datetime | None = None
    completed_at: datetime | None = None

    actual_ms: int | None = None
    status: BudgetStatus = BudgetStatus.HEALTHY

    decision: BudgetDecision | None = None
    decision_reason: str | None = None

    # -- computed helpers ---------------------------------------------------

    @property
    def elapsed_ms(self) -> int:
        if self.actual_ms is not None:
            return self.actual_ms
        if self.started_at is None:
            return 0
        end = self.completed_at or datetime.now(UTC)
        return int((end - self.started_at).total_seconds() * 1000)

    @property
    def remaining_ms(self) -> int:
        return max(0, self.budget_ms - self.elapsed_ms)

    @property
    def consumption_percent(self) -> float:
        if self.budget_ms == 0:
            return 100.0
        return (self.elapsed_ms / self.budget_ms) * 100

    def update_status(self) -> BudgetStatus:
        pct = self.consumption_percent
        if pct > 100:
            self.status = BudgetStatus.EXCEEDED
        elif pct > 90:
            self.status = BudgetStatus.CRITICAL
        elif pct > 70:
            self.status = BudgetStatus.WARNING
        else:
            self.status = BudgetStatus.HEALTHY
        return self.status

    def start(self) -> None:
        self.started_at = datetime.now(UTC)

    def complete(self) -> None:
        self.completed_at = datetime.now(UTC)
        self.actual_ms = self.elapsed_ms
        self.update_status()


class LatencyBudget(BaseModel):
    """Budget for an entire task execution."""

    budget_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str
    task_name: str
    domain: str

    total_budget_ms: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    steps: list[StepBudget] = Field(default_factory=list)
    current_step_index: int = 0

    extensions_granted: int = 0
    max_extensions: int = 2

    final_status: BudgetStatus | None = None
    final_decision: BudgetDecision | None = None

    # -- computed helpers ---------------------------------------------------

    @property
    def elapsed_ms(self) -> int:
        return sum(s.elapsed_ms for s in self.steps)

    @property
    def remaining_ms(self) -> int:
        return max(0, self.total_budget_ms - self.elapsed_ms)

    @property
    def consumption_percent(self) -> float:
        if self.total_budget_ms == 0:
            return 100.0
        return (self.elapsed_ms / self.total_budget_ms) * 100

    @property
    def current_step(self) -> StepBudget | None:
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def get_status(self) -> BudgetStatus:
        pct = self.consumption_percent
        if pct > 100:
            return BudgetStatus.EXCEEDED
        if pct > 90:
            return BudgetStatus.CRITICAL
        if pct > 70:
            return BudgetStatus.WARNING
        return BudgetStatus.HEALTHY

    # -- mutations ----------------------------------------------------------

    def add_step(
        self,
        step_id: str,
        step_name: str,
        capability: str,
        budget_ms: int,
    ) -> StepBudget:
        step = StepBudget(
            step_id=step_id,
            step_name=step_name,
            capability=capability,
            budget_ms=budget_ms,
        )
        self.steps.append(step)
        return step

    def redistribute_budget(self) -> None:
        """Redistribute remaining budget among pending steps."""
        remaining = self.remaining_ms
        pending = [
            s for s in self.steps[self.current_step_index + 1 :]
            if s.actual_ms is None
        ]
        if not pending:
            return
        per_step = remaining // len(pending)
        for step in pending:
            step.budget_ms = per_step

    def request_extension(self, extra_ms: int) -> bool:
        if self.extensions_granted >= self.max_extensions:
            return False
        self.total_budget_ms += extra_ms
        self.extensions_granted += 1
        return True

    # -- serialisation ------------------------------------------------------

    def to_dashboard_dict(self) -> dict[str, Any]:
        return {
            "budget_id": self.budget_id,
            "trace_id": self.trace_id,
            "task_name": self.task_name,
            "domain": self.domain,
            "total_budget_ms": self.total_budget_ms,
            "elapsed_ms": self.elapsed_ms,
            "remaining_ms": self.remaining_ms,
            "consumption_percent": round(self.consumption_percent, 1),
            "status": self.get_status().value,
            "current_step_index": self.current_step_index,
            "steps": [
                {
                    "step_id": s.step_id,
                    "step_name": s.step_name,
                    "capability": s.capability,
                    "budget_ms": s.budget_ms,
                    "elapsed_ms": s.elapsed_ms,
                    "status": s.status.value,
                    "consumption_percent": round(s.consumption_percent, 1),
                }
                for s in self.steps
            ],
            "extensions_granted": self.extensions_granted,
        }
