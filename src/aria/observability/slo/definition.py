"""SLO definition models."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SLOType(str, Enum):
    LATENCY = "latency"
    AVAILABILITY = "availability"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"


class Percentile(str, Enum):
    P50 = "p50"
    P90 = "p90"
    P95 = "p95"
    P99 = "p99"


class SLOTarget(BaseModel):
    """A specific SLO target (e.g. p95 latency <= 2000ms)."""

    percentile: Percentile
    threshold_ms: int
    threshold_percent: float | None = None

    def check(self, value: float) -> bool:
        if self.threshold_ms:
            return value <= self.threshold_ms
        if self.threshold_percent is not None:
            return value <= self.threshold_percent
        return True


class SLOBudget(BaseModel):
    """Time budget allocated for a component."""

    component: str
    allocated_ms: int
    consumed_ms: int = 0
    sub_budgets: dict[str, int] = Field(default_factory=dict)

    @property
    def remaining_ms(self) -> int:
        return max(0, self.allocated_ms - self.consumed_ms)

    @property
    def consumption_percent(self) -> float:
        if self.allocated_ms == 0:
            return 100.0
        return (self.consumed_ms / self.allocated_ms) * 100

    def consume(self, ms: int) -> bool:
        """Consume budget. Returns True if still within budget."""
        self.consumed_ms += ms
        return self.consumed_ms <= self.allocated_ms

    def can_afford(self, ms: int) -> bool:
        return self.remaining_ms >= ms


class ServiceSLO(BaseModel):
    """SLO for an internal service/component."""

    service_name: str
    slo_type: SLOType = SLOType.LATENCY
    targets: list[SLOTarget] = Field(default_factory=list)
    budget_percent: float = 100.0
    fixed_budget_ms: int | None = None
    description: str | None = None

    def get_budget(self, parent_budget_ms: int) -> int:
        if self.fixed_budget_ms is not None:
            return self.fixed_budget_ms
        return int(parent_budget_ms * self.budget_percent / 100)


class UserFacingSLO(BaseModel):
    """User-facing SLO that drives internal budgets."""

    slo_id: str
    name: str
    description: str
    slo_type: SLOType = SLOType.LATENCY
    primary_target: SLOTarget
    secondary_targets: list[SLOTarget] = Field(default_factory=list)
    business_impact: str = "medium"
    service_slos: list[ServiceSLO] = Field(default_factory=list)

    @property
    def total_budget_ms(self) -> int:
        return self.primary_target.threshold_ms

    def allocate_budgets(self) -> dict[str, SLOBudget]:
        total = self.total_budget_ms
        return {
            slo.service_name: SLOBudget(
                component=slo.service_name,
                allocated_ms=slo.get_budget(total),
            )
            for slo in self.service_slos
        }


# ---------------------------------------------------------------------------
# Pre-defined ARIA SLOs
# ---------------------------------------------------------------------------

ARIA_SLOS: dict[str, UserFacingSLO] = {
    "job_apply": UserFacingSLO(
        slo_id="job_apply",
        name="Apply to Job",
        description="Complete job application flow",
        primary_target=SLOTarget(percentile=Percentile.P95, threshold_ms=120_000),
        secondary_targets=[SLOTarget(percentile=Percentile.P50, threshold_ms=60_000)],
        business_impact="high",
        service_slos=[
            ServiceSLO(service_name="brain", budget_percent=15),
            ServiceSLO(service_name="eye", budget_percent=25),
            ServiceSLO(service_name="hand", budget_percent=40),
            ServiceSLO(service_name="network", budget_percent=15),
            ServiceSLO(service_name="buffer", budget_percent=5),
        ],
    ),
    "desktop_task": UserFacingSLO(
        slo_id="desktop_task",
        name="Desktop Automation Task",
        description="Complete a desktop automation task",
        primary_target=SLOTarget(percentile=Percentile.P95, threshold_ms=30_000),
        business_impact="medium",
        service_slos=[
            ServiceSLO(service_name="brain", budget_percent=20),
            ServiceSLO(service_name="eye", budget_percent=30),
            ServiceSLO(service_name="hand", budget_percent=40),
            ServiceSLO(service_name="buffer", budget_percent=10),
        ],
    ),
    "quick_action": UserFacingSLO(
        slo_id="quick_action",
        name="Quick Action",
        description="Fast single action",
        primary_target=SLOTarget(percentile=Percentile.P95, threshold_ms=5_000),
        business_impact="low",
        service_slos=[
            ServiceSLO(service_name="brain", budget_percent=20),
            ServiceSLO(service_name="hand", budget_percent=60),
            ServiceSLO(service_name="buffer", budget_percent=20),
        ],
    ),
}
