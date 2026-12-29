"""Tests for the SLO system."""

from __future__ import annotations

from aria.observability.slo.allocator import BudgetAllocator
from aria.observability.slo.definition import (
    ARIA_SLOS,
    Percentile,
    SLOBudget,
    SLOTarget,
    UserFacingSLO,
)
from aria.observability.slo.enforcer import SLOEnforcer, ViolationHandler, ViolationType


# ---------------------------------------------------------------------------
# SLOTarget
# ---------------------------------------------------------------------------


def test_slo_target_check() -> None:
    target = SLOTarget(percentile=Percentile.P95, threshold_ms=2000)
    assert target.check(1500) is True
    assert target.check(2000) is True
    assert target.check(2500) is False


# ---------------------------------------------------------------------------
# SLOBudget
# ---------------------------------------------------------------------------


def test_slo_budget_consume() -> None:
    budget = SLOBudget(component="eye", allocated_ms=3000)
    assert budget.can_afford(2000) is True
    assert budget.consume(2000) is True
    assert budget.remaining_ms == 1000
    assert budget.consume(2000) is False  # now over


def test_slo_budget_consumption_percent() -> None:
    budget = SLOBudget(component="hand", allocated_ms=1000)
    budget.consume(500)
    assert budget.consumption_percent == 50.0


# ---------------------------------------------------------------------------
# UserFacingSLO & ARIA_SLOS
# ---------------------------------------------------------------------------


def test_aria_slos_defined() -> None:
    assert "job_apply" in ARIA_SLOS
    assert "desktop_task" in ARIA_SLOS
    assert "quick_action" in ARIA_SLOS


def test_job_apply_slo_budget_allocation() -> None:
    slo = ARIA_SLOS["job_apply"]
    budgets = slo.allocate_budgets()
    assert "brain" in budgets
    assert "eye" in budgets
    assert "hand" in budgets
    total = sum(b.allocated_ms for b in budgets.values())
    assert total == slo.total_budget_ms


# ---------------------------------------------------------------------------
# BudgetAllocator
# ---------------------------------------------------------------------------


def test_allocator_allocate_and_consume() -> None:
    allocator = BudgetAllocator()
    budgets = allocator.allocate_for_task("t1", "job_apply")
    assert "brain" in budgets

    within, budget = allocator.consume_budget("t1", "brain", 5000)
    assert within is True
    assert budget is not None
    assert budget.consumed_ms == 5000


def test_allocator_can_afford() -> None:
    allocator = BudgetAllocator()
    allocator.allocate_for_task("t2", "desktop_task")
    assert allocator.can_afford_operation("t2", "brain", 100) is True
    assert allocator.can_afford_operation("t2", "brain", 999_999) is False


def test_allocator_complete_allocation() -> None:
    allocator = BudgetAllocator()
    allocator.allocate_for_task("t3", "job_apply")
    allocator.consume_budget("t3", "brain", 1000)
    result = allocator.complete_allocation("t3")
    assert result is not None
    assert result["total_consumed_ms"] >= 1000
    # Second call returns None (already completed)
    assert allocator.complete_allocation("t3") is None


# ---------------------------------------------------------------------------
# SLOEnforcer
# ---------------------------------------------------------------------------


def test_enforcer_start_and_proceed() -> None:
    enforcer = SLOEnforcer()
    info = enforcer.start_task("t10", "job_apply")
    assert "brain" in info

    can, remaining = enforcer.can_proceed("t10", "brain", 1000)
    assert can is True
    assert remaining > 0


def test_enforcer_record_within_budget() -> None:
    enforcer = SLOEnforcer()
    enforcer.start_task("t11", "desktop_task")
    violation = enforcer.record_operation("t11", "brain", 100)
    assert violation is None  # within budget


def test_enforcer_record_exceeds_budget() -> None:
    enforcer = SLOEnforcer()
    enforcer.start_task("t12", "quick_action")
    # quick_action brain budget = 20% of 5000 = 1000ms
    violation = enforcer.record_operation("t12", "brain", 5000)
    assert violation is not None
    assert violation.violation_type == ViolationType.BUDGET_EXCEEDED


def test_enforcer_percentile_latency() -> None:
    enforcer = SLOEnforcer()
    enforcer.start_task("t13", "desktop_task")
    enforcer.record_operation("t13", "hand", 100, slo_id="desktop_task")
    enforcer.record_operation("t13", "hand", 200, slo_id="desktop_task")
    enforcer.record_operation("t13", "hand", 300, slo_id="desktop_task")
    p95 = enforcer.get_percentile_latency("desktop_task", "hand", Percentile.P95)
    assert p95 is not None
    assert p95 == 300


def test_enforcer_complete_task() -> None:
    enforcer = SLOEnforcer()
    enforcer.start_task("t14", "job_apply")
    enforcer.record_operation("t14", "brain", 500)
    result = enforcer.complete_task("t14")
    assert result is not None


# ---------------------------------------------------------------------------
# ViolationHandler
# ---------------------------------------------------------------------------


def test_violation_handler_counts() -> None:
    handler = ViolationHandler()
    from aria.observability.slo.enforcer import Violation

    v = Violation(
        violation_type=ViolationType.BUDGET_EXCEEDED,
        slo_id="test",
        service="brain",
        threshold_ms=1000,
        actual_ms=2000,
        overage_ms=1000,
        overage_percent=100.0,
    )
    action = handler.handle(v)
    assert action in {"log_only", "alert_warning", "alert_critical"}
    assert handler.get_violation_count("test", "brain") == 1
