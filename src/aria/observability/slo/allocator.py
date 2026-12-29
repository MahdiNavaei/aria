"""Budget allocator — distributes SLO budgets across operations."""

from __future__ import annotations

from enum import Enum
from typing import Any

from aria.observability.slo.definition import ARIA_SLOS, SLOBudget, UserFacingSLO
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AllocationStrategy(str, Enum):
    FIXED = "fixed"
    PROPORTIONAL = "proportional"
    ADAPTIVE = "adaptive"
    PRIORITY = "priority"


class BudgetAllocator:
    """Allocate and track SLO budgets for task executions."""

    def __init__(self, strategy: AllocationStrategy = AllocationStrategy.FIXED) -> None:
        self._strategy = strategy
        self._slos: dict[str, UserFacingSLO] = dict(ARIA_SLOS)
        self._active: dict[str, dict[str, SLOBudget]] = {}

    def allocate_for_task(
        self,
        trace_id: str,
        task_type: str,
        steps: list[dict[str, Any]] | None = None,
    ) -> dict[str, SLOBudget]:
        slo = self._slos.get(task_type) or self._slos.get("desktop_task")
        if slo is None:
            # Fallback: create a simple default allocation
            slo = UserFacingSLO(
                slo_id="fallback",
                name="Fallback",
                description="Default fallback SLO",
                primary_target=__import__(
                    "aria.observability.slo.definition", fromlist=["SLOTarget"]
                ).SLOTarget(percentile="p95", threshold_ms=60_000),
            )
        budgets = slo.allocate_budgets()
        self._active[trace_id] = budgets
        logger.info(
            "Budget allocated",
            trace_id=trace_id,
            task_type=task_type,
            total_budget_ms=slo.total_budget_ms,
            services=list(budgets.keys()),
        )
        return budgets

    def consume_budget(
        self,
        trace_id: str,
        service: str,
        consumed_ms: int,
    ) -> tuple[bool, SLOBudget | None]:
        allocs = self._active.get(trace_id)
        if not allocs:
            return True, None
        budget = allocs.get(service)
        if not budget:
            return True, None
        within = budget.consume(consumed_ms)
        if not within:
            logger.warning(
                "Budget exceeded",
                trace_id=trace_id,
                service=service,
                consumed_ms=budget.consumed_ms,
                allocated_ms=budget.allocated_ms,
            )
        return within, budget

    def get_remaining_budget(self, trace_id: str, service: str) -> int:
        allocs = self._active.get(trace_id)
        if not allocs:
            return 0
        budget = allocs.get(service)
        return budget.remaining_ms if budget else 0

    def can_afford_operation(self, trace_id: str, service: str, estimated_ms: int) -> bool:
        return self.get_remaining_budget(trace_id, service) >= estimated_ms

    def rebalance(self, trace_id: str) -> None:
        allocs = self._active.get(trace_id)
        if not allocs:
            return
        unused_total = 0
        needy: list[str] = []
        for service, budget in allocs.items():
            if budget.consumption_percent < 50:
                unused = budget.remaining_ms // 2
                unused_total += unused
                budget.allocated_ms -= unused
            elif budget.consumption_percent > 90:
                needy.append(service)
        if needy and unused_total > 0:
            per = unused_total // len(needy)
            for service in needy:
                allocs[service].allocated_ms += per
        logger.info("Budget rebalanced", trace_id=trace_id, redistributed_ms=unused_total)

    def complete_allocation(self, trace_id: str) -> dict[str, Any] | None:
        allocs = self._active.pop(trace_id, None)
        if not allocs:
            return None
        return {
            "trace_id": trace_id,
            "allocations": {
                name: {
                    "allocated_ms": b.allocated_ms,
                    "consumed_ms": b.consumed_ms,
                    "remaining_ms": b.remaining_ms,
                    "consumption_percent": round(b.consumption_percent, 1),
                }
                for name, b in allocs.items()
            },
            "total_consumed_ms": sum(b.consumed_ms for b in allocs.values()),
        }
