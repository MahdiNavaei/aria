"""SLO enforcer — enforces SLO compliance during execution."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.observability.slo.allocator import BudgetAllocator
from aria.observability.slo.definition import Percentile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ViolationType(str, Enum):
    BUDGET_EXCEEDED = "budget_exceeded"
    LATENCY_EXCEEDED = "latency_exceeded"
    ERROR_RATE_EXCEEDED = "error_rate_exceeded"


class Violation(BaseModel):
    """An SLO violation event."""

    violation_id: str = Field(
        default_factory=lambda: f"viol-{datetime.now(UTC).timestamp():.0f}",
    )
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    violation_type: ViolationType
    slo_id: str
    service: str

    threshold_ms: int
    actual_ms: int
    overage_ms: int
    overage_percent: float

    trace_id: str | None = None
    step_id: str | None = None

    business_impact: str = "medium"
    user_visible: bool = True


class ViolationHandler:
    """Handle SLO violations."""

    def __init__(self) -> None:
        self._violation_counts: dict[str, int] = {}

    def handle(self, violation: Violation) -> str:
        key = f"{violation.slo_id}:{violation.service}"
        self._violation_counts[key] = self._violation_counts.get(key, 0) + 1
        logger.warning(
            "SLO violation",
            slo_id=violation.slo_id,
            service=violation.service,
            threshold_ms=violation.threshold_ms,
            actual_ms=violation.actual_ms,
            overage_percent=round(violation.overage_percent, 1),
        )
        if violation.overage_percent > 100:
            return "alert_critical"
        if violation.overage_percent > 50:
            return "alert_warning"
        return "log_only"

    def get_violation_count(self, slo_id: str, service: str) -> int:
        return self._violation_counts.get(f"{slo_id}:{service}", 0)


class SLOEnforcer:
    """Enforce SLO compliance during task execution."""

    def __init__(self) -> None:
        self._allocator = BudgetAllocator()
        self._handler = ViolationHandler()
        self._operation_latencies: dict[str, list[int]] = {}

    def start_task(
        self,
        trace_id: str,
        task_type: str,
        steps: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        budgets = self._allocator.allocate_for_task(trace_id, task_type, steps)
        return {
            service: {"allocated_ms": b.allocated_ms, "remaining_ms": b.remaining_ms}
            for service, b in budgets.items()
        }

    def can_proceed(
        self,
        trace_id: str,
        service: str,
        estimated_ms: int,
    ) -> tuple[bool, int]:
        can = self._allocator.can_afford_operation(trace_id, service, estimated_ms)
        remaining = self._allocator.get_remaining_budget(trace_id, service)
        if not can:
            logger.info(
                "Operation may exceed budget",
                trace_id=trace_id,
                service=service,
                estimated_ms=estimated_ms,
                remaining_ms=remaining,
            )
        return can, remaining

    def record_operation(
        self,
        trace_id: str,
        service: str,
        actual_ms: int,
        slo_id: str = "default",
    ) -> Violation | None:
        within, budget = self._allocator.consume_budget(trace_id, service, actual_ms)
        if not budget:
            return None
        key = f"{slo_id}:{service}"
        self._operation_latencies.setdefault(key, []).append(actual_ms)
        if not within:
            violation = Violation(
                violation_type=ViolationType.BUDGET_EXCEEDED,
                slo_id=slo_id,
                service=service,
                threshold_ms=budget.allocated_ms,
                actual_ms=budget.consumed_ms,
                overage_ms=budget.consumed_ms - budget.allocated_ms,
                overage_percent=(budget.consumed_ms - budget.allocated_ms)
                / max(1, budget.allocated_ms)
                * 100,
                trace_id=trace_id,
            )
            self._handler.handle(violation)
            return violation
        return None

    def request_rebalance(self, trace_id: str) -> None:
        self._allocator.rebalance(trace_id)

    def complete_task(self, trace_id: str) -> dict[str, Any] | None:
        return self._allocator.complete_allocation(trace_id)

    def get_percentile_latency(
        self,
        slo_id: str,
        service: str,
        percentile: Percentile,
    ) -> int | None:
        key = f"{slo_id}:{service}"
        latencies = self._operation_latencies.get(key, [])
        if not latencies:
            return None
        sorted_lat = sorted(latencies)
        p_map = {Percentile.P50: 0.5, Percentile.P90: 0.9, Percentile.P95: 0.95, Percentile.P99: 0.99}
        p = p_map.get(percentile, 0.95)
        idx = int(len(sorted_lat) * p)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]
