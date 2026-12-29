from __future__ import annotations

from aria.eval_harness.budgets import enforce_run_budget, enforce_scenario_budget
from aria.eval_harness.models import EvalBudget, EvalRunBudget


def test_phase7_scenario_budget_enforcement_detects_violations() -> None:
    violations = enforce_scenario_budget(
        budget=EvalBudget(max_tool_calls=2, max_retries=1, max_tokens=100),
        metrics={"tool_calls": 3, "retries": 2, "tokens": 150},
    )
    assert "max_tool_calls_exceeded" in violations
    assert "max_retries_exceeded" in violations
    assert "max_tokens_exceeded" in violations


def test_phase7_run_budget_enforcement_detects_overflow() -> None:
    violations = enforce_run_budget(
        budget=EvalRunBudget(max_total_cost_usd=1.0, max_total_latency_ms=1000),
        total_cost_usd=1.2,
        total_latency_ms=1500,
    )
    assert violations == ["max_total_cost_exceeded", "max_total_latency_exceeded"]
