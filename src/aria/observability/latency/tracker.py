"""Budget tracker — manages latency budgets for task executions."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from aria.observability.latency.budget import (
    BudgetDecision,
    BudgetStatus,
    LatencyBudget,
    StepBudget,
)
from aria.observability.latency.config import DEFAULT_BUDGETS
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class BudgetTracker:
    """Create, track and decide on latency budgets."""

    def __init__(self) -> None:
        self._active_budgets: dict[str, LatencyBudget] = {}
        self._budget_configs: dict[str, dict[str, Any]] = dict(DEFAULT_BUDGETS)

    # -- lifecycle ----------------------------------------------------------

    def create_budget(
        self,
        trace_id: str,
        task_name: str,
        domain: str,
        steps: list[dict[str, Any]],
    ) -> LatencyBudget:
        config = self._budget_configs.get(domain, self._budget_configs["default"])
        total_budget_ms = int(config.get("task_budget_ms", 60_000))

        budget = LatencyBudget(
            trace_id=trace_id,
            task_name=task_name,
            domain=domain,
            total_budget_ms=total_budget_ms,
        )

        for step in steps:
            capability = step.get("capability", "unknown")
            step_budget_ms = self._get_step_budget(capability, config)
            budget.add_step(
                step_id=step.get("step_id", str(uuid4())),
                step_name=step.get("name", capability),
                capability=capability,
                budget_ms=step_budget_ms,
            )

        self._active_budgets[trace_id] = budget

        logger.info(
            "Budget created",
            trace_id=trace_id,
            task=task_name,
            total_budget_ms=total_budget_ms,
            steps=len(steps),
        )
        return budget

    def start_step(self, trace_id: str, step_id: str) -> StepBudget | None:
        budget = self._active_budgets.get(trace_id)
        if not budget:
            return None
        for i, step in enumerate(budget.steps):
            if step.step_id == step_id:
                step.start()
                budget.current_step_index = i
                return step
        return None

    def complete_step(
        self,
        trace_id: str,
        step_id: str,
    ) -> tuple[StepBudget | None, BudgetDecision]:
        budget = self._active_budgets.get(trace_id)
        if not budget:
            return None, BudgetDecision.CONTINUE

        step: StepBudget | None = None
        for s in budget.steps:
            if s.step_id == step_id:
                step = s
                step.complete()
                break

        if not step:
            return None, BudgetDecision.CONTINUE

        decision = self._make_decision(budget, step)
        step.decision = decision

        logger.info(
            "Step completed",
            trace_id=trace_id,
            step_id=step_id,
            actual_ms=step.actual_ms,
            budget_ms=step.budget_ms,
            status=step.status.value,
            decision=decision.value,
        )
        return step, decision

    def complete_budget(self, trace_id: str) -> LatencyBudget | None:
        budget = self._active_budgets.pop(trace_id, None)
        if budget:
            budget.final_status = budget.get_status()
        return budget

    # -- queries ------------------------------------------------------------

    def get_budget(self, trace_id: str) -> LatencyBudget | None:
        return self._active_budgets.get(trace_id)

    def get_all_active_budgets(self) -> list[LatencyBudget]:
        return list(self._active_budgets.values())

    # -- internals ----------------------------------------------------------

    def _get_step_budget(self, capability: str, config: dict[str, Any]) -> int:
        caps: dict[str, int] = config.get("capabilities", {})
        if capability in caps:
            return caps[capability]
        if capability.startswith("eye."):
            return int(config.get("eye_budget_ms", 3_000))
        if capability.startswith(("hand.", "web.")):
            return int(config.get("hand_budget_ms", 2_000))
        if capability.startswith("brain."):
            return int(config.get("brain_budget_ms", 5_000))
        return int(config.get("default_step_budget_ms", 5_000))

    @staticmethod
    def _make_decision(budget: LatencyBudget, step: StepBudget) -> BudgetDecision:
        step_status = step.status
        overall_status = budget.get_status()

        if step_status == BudgetStatus.HEALTHY:
            return BudgetDecision.CONTINUE

        if step_status == BudgetStatus.EXCEEDED and overall_status in {
            BudgetStatus.HEALTHY,
            BudgetStatus.WARNING,
        }:
            budget.redistribute_budget()
            return BudgetDecision.REDUCE_REMAINING

        if overall_status == BudgetStatus.CRITICAL:
            if budget.request_extension(budget.total_budget_ms // 4):
                return BudgetDecision.EXTEND
            return BudgetDecision.ASK_HUMAN

        if overall_status == BudgetStatus.EXCEEDED:
            return BudgetDecision.ABORT

        return BudgetDecision.CONTINUE


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_tracker: BudgetTracker | None = None


def get_budget_tracker() -> BudgetTracker:
    """Return the global budget tracker."""
    global _tracker  # noqa: PLW0603
    if _tracker is None:
        _tracker = BudgetTracker()
    return _tracker
