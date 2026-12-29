"""Tests for the latency budget system."""

from __future__ import annotations

import time

from aria.observability.latency.budget import (
    BudgetDecision,
    BudgetStatus,
    LatencyBudget,
    StepBudget,
)
from aria.observability.latency.config import DEFAULT_BUDGETS, load_budget_config
from aria.observability.latency.tracker import BudgetTracker


# ---------------------------------------------------------------------------
# StepBudget
# ---------------------------------------------------------------------------


def test_step_budget_start_complete() -> None:
    step = StepBudget(step_id="s1", step_name="click", capability="web.click", budget_ms=1000)
    assert step.elapsed_ms == 0
    step.start()
    assert step.started_at is not None
    time.sleep(0.01)
    step.complete()
    assert step.actual_ms is not None
    assert step.actual_ms >= 10  # at least 10ms


def test_step_budget_status_healthy() -> None:
    step = StepBudget(step_id="s1", step_name="nav", capability="web.navigate", budget_ms=5000)
    step.actual_ms = 2000
    step.update_status()
    assert step.status == BudgetStatus.HEALTHY


def test_step_budget_status_exceeded() -> None:
    step = StepBudget(step_id="s1", step_name="slow", capability="web.fill", budget_ms=500)
    step.actual_ms = 600
    step.update_status()
    assert step.status == BudgetStatus.EXCEEDED


# ---------------------------------------------------------------------------
# LatencyBudget
# ---------------------------------------------------------------------------


def test_latency_budget_add_step() -> None:
    budget = LatencyBudget(trace_id="t1", task_name="Apply", domain="job_apply", total_budget_ms=60_000)
    budget.add_step("s1", "Navigate", "web.navigate", 5000)
    budget.add_step("s2", "Click", "web.click", 500)
    assert len(budget.steps) == 2
    assert budget.current_step is not None
    assert budget.current_step.step_id == "s1"


def test_latency_budget_consumption() -> None:
    budget = LatencyBudget(trace_id="t2", task_name="Apply", domain="job_apply", total_budget_ms=10_000)
    s1 = budget.add_step("s1", "A", "web.click", 5000)
    s1.actual_ms = 3000
    s2 = budget.add_step("s2", "B", "web.fill", 5000)
    s2.actual_ms = 4000
    assert budget.elapsed_ms == 7000
    assert budget.remaining_ms == 3000
    assert 60 < budget.consumption_percent < 80


def test_latency_budget_redistribute() -> None:
    budget = LatencyBudget(trace_id="t3", task_name="T", domain="default", total_budget_ms=10_000)
    s1 = budget.add_step("s1", "A", "web.click", 3000)
    s1.actual_ms = 5000  # exceeded
    budget.add_step("s2", "B", "web.fill", 3000)
    budget.add_step("s3", "C", "web.wait", 3000)
    budget.current_step_index = 0
    budget.redistribute_budget()
    # remaining = 10000 - 5000 = 5000, split across s2 and s3 = 2500 each
    assert budget.steps[1].budget_ms == 2500
    assert budget.steps[2].budget_ms == 2500


def test_latency_budget_extension() -> None:
    budget = LatencyBudget(trace_id="t4", task_name="T", domain="default", total_budget_ms=10_000)
    assert budget.request_extension(5000) is True
    assert budget.total_budget_ms == 15_000
    assert budget.request_extension(5000) is True
    assert budget.request_extension(5000) is False  # max 2 extensions


def test_latency_budget_to_dashboard_dict() -> None:
    budget = LatencyBudget(trace_id="t5", task_name="T", domain="default", total_budget_ms=5000)
    budget.add_step("s1", "A", "web.click", 2000)
    d = budget.to_dashboard_dict()
    assert d["trace_id"] == "t5"
    assert d["total_budget_ms"] == 5000
    assert len(d["steps"]) == 1


# ---------------------------------------------------------------------------
# BudgetTracker
# ---------------------------------------------------------------------------


def test_tracker_create_budget() -> None:
    tracker = BudgetTracker()
    budget = tracker.create_budget(
        trace_id="t10",
        task_name="Apply",
        domain="job_apply",
        steps=[
            {"step_id": "s1", "name": "Nav", "capability": "web.navigate"},
            {"step_id": "s2", "name": "Fill", "capability": "web.fill"},
        ],
    )
    assert budget.trace_id == "t10"
    assert len(budget.steps) == 2
    assert budget.total_budget_ms == 120_000  # job_apply config


def test_tracker_start_complete_step() -> None:
    tracker = BudgetTracker()
    tracker.create_budget(
        trace_id="t11",
        task_name="T",
        domain="default",
        steps=[{"step_id": "s1", "capability": "web.click"}],
    )
    step = tracker.start_step("t11", "s1")
    assert step is not None
    assert step.started_at is not None

    time.sleep(0.01)
    completed, decision = tracker.complete_step("t11", "s1")
    assert completed is not None
    assert completed.actual_ms is not None
    assert isinstance(decision, BudgetDecision)


def test_tracker_decision_continue_when_healthy() -> None:
    tracker = BudgetTracker()
    tracker.create_budget(
        trace_id="t12",
        task_name="T",
        domain="default",
        steps=[{"step_id": "s1", "capability": "web.click"}],
    )
    tracker.start_step("t12", "s1")
    # Immediately complete — near-zero elapsed → healthy
    _, decision = tracker.complete_step("t12", "s1")
    assert decision == BudgetDecision.CONTINUE


def test_tracker_complete_budget() -> None:
    tracker = BudgetTracker()
    tracker.create_budget(trace_id="t13", task_name="T", domain="default", steps=[])
    assert tracker.get_budget("t13") is not None
    result = tracker.complete_budget("t13")
    assert result is not None
    assert tracker.get_budget("t13") is None


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------


def test_default_budgets_structure() -> None:
    assert "default" in DEFAULT_BUDGETS
    assert "job_apply" in DEFAULT_BUDGETS
    assert "desktop" in DEFAULT_BUDGETS
    assert DEFAULT_BUDGETS["default"]["task_budget_ms"] == 60_000


def test_load_budget_config_none() -> None:
    result = load_budget_config(None)
    assert result is DEFAULT_BUDGETS
