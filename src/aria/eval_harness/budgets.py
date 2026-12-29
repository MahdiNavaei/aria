"""Budget enforcement helpers for evaluation scenarios."""

from __future__ import annotations

from aria.eval_harness.models import EvalBudget, EvalRunBudget


def enforce_scenario_budget(*, budget: EvalBudget, metrics: dict[str, float]) -> list[str]:
    """Return a list of budget violations for one scenario."""

    violations: list[str] = []
    tool_calls = float(metrics.get("tool_calls", 0.0))
    retries = float(metrics.get("retries", 0.0))
    tokens = float(metrics.get("tokens", 0.0))
    latency_ms = float(metrics.get("latency_ms", 0.0))
    teacher_calls = float(metrics.get("teacher_calls", 0.0))
    judge_calls = float(metrics.get("judge_calls", 0.0))
    cost_usd = float(metrics.get("cost_usd", 0.0))

    if tool_calls > budget.max_tool_calls:
        violations.append("max_tool_calls_exceeded")
    if retries > budget.max_retries:
        violations.append("max_retries_exceeded")
    if tokens > budget.max_tokens:
        violations.append("max_tokens_exceeded")
    if latency_ms > budget.max_latency_ms:
        violations.append("max_latency_exceeded")
    if teacher_calls > budget.max_teacher_calls:
        violations.append("max_teacher_calls_exceeded")
    if judge_calls > budget.max_judge_calls:
        violations.append("max_judge_calls_exceeded")
    if cost_usd > budget.max_cost_usd:
        violations.append("max_cost_exceeded")
    return violations


def enforce_run_budget(
    *,
    budget: EvalRunBudget,
    total_cost_usd: float,
    total_latency_ms: float,
) -> list[str]:
    """Return run-level budget violations."""

    violations: list[str] = []
    if total_cost_usd > budget.max_total_cost_usd:
        violations.append("max_total_cost_exceeded")
    if total_latency_ms > budget.max_total_latency_ms:
        violations.append("max_total_latency_exceeded")
    return violations
