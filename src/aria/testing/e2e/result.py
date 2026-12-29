"""E2E execution result models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.testing.e2e.scenario import ExpectedBehavior  # noqa: TC001


class BehaviorResult(BaseModel):
    """Verification result for one expected behavior."""

    expected: ExpectedBehavior
    occurred: bool = False
    passed: bool = False
    actual_value: Any = None
    error: str | None = None


class StepResult(BaseModel):
    """Execution result for one scenario step."""

    step_index: int
    step_type: str
    passed: bool = False
    error: str | None = None
    behavior_results: list[BehaviorResult] = Field(default_factory=list)
    duration_ms: int = 0


class E2ETestResult(BaseModel):
    """Top-level E2E result for one scenario run."""

    scenario_id: str
    scenario_name: str

    passed: bool = True
    setup_completed: bool = False
    failure_reason: str | None = None
    error: str | None = None
    outcome_errors: list[str] = Field(default_factory=list)

    step_results: list[StepResult] = Field(default_factory=list)

    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int = 0

    def to_ci_format(self) -> dict[str, Any]:
        """Export compact CI-friendly payload."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "passed": self.passed,
            "failure_reason": self.failure_reason,
            "error": self.error,
            "outcome_errors": self.outcome_errors,
            "step_count": len(self.step_results),
            "duration_ms": self.duration_ms,
        }

    def to_markdown(self) -> str:
        """Render a markdown summary."""
        status = "PASS" if self.passed else "FAIL"
        lines = [
            f"# E2E Result: {self.scenario_name}",
            "",
            f"- Scenario ID: `{self.scenario_id}`",
            f"- Status: **{status}**",
            f"- Duration: `{self.duration_ms}ms`",
            "",
            "## Steps",
            "",
        ]
        for step in self.step_results:
            step_status = "PASS" if step.passed else "FAIL"
            lines.append(
                (
                    f"- Step {step.step_index} (`{step.step_type}`): "
                    f"{step_status} ({step.duration_ms}ms)"
                ),
            )
            if step.error:
                lines.append(f"  - Error: {step.error}")

        if self.outcome_errors:
            lines.extend(["", "## Outcome Errors", ""])
            lines.extend(f"- {item}" for item in self.outcome_errors)

        if self.failure_reason:
            lines.extend(["", f"Failure reason: {self.failure_reason}"])

        return "\n".join(lines)
