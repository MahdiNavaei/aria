"""Regression report schema for golden trace runs."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.testing.golden.trace import ExpectedOutcome  # noqa: TC001


class OutcomeResult(BaseModel):
    """Verification result for a single expected outcome."""

    outcome: ExpectedOutcome
    passed: bool = False
    actual_value: Any = None
    error: str | None = None


class TraceResult(BaseModel):
    """Execution result for a single trace."""

    trace_id: str
    trace_version: str
    domain: str

    passed: bool = False
    is_regression: bool = False
    failure_reason: str | None = None
    error: str | None = None
    replay_match_rate: float | None = None
    outcome_results: list[OutcomeResult] = Field(default_factory=list)

    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int | None = None


class RegressionReport(BaseModel):
    """Summary report for one golden trace run."""

    report_id: str = Field(
        default_factory=lambda: f"report_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}",
    )
    total_traces: int
    passed: int = 0
    failed: int = 0
    results: list[TraceResult] = Field(default_factory=list)
    regressions: list[TraceResult] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int | None = None

    @property
    def success_rate(self) -> float:
        """Compute pass rate."""
        if self.total_traces == 0:
            return 0.0
        return self.passed / self.total_traces

    @property
    def has_regressions(self) -> bool:
        """Return True when at least one regression is detected."""
        return bool(self.regressions)

    def to_ci_format(self) -> dict[str, Any]:
        """Export compact CI-friendly JSON shape."""
        return {
            "success": self.failed == 0 and not self.has_regressions,
            "summary": {
                "total": self.total_traces,
                "passed": self.passed,
                "failed": self.failed,
                "success_rate": f"{self.success_rate:.1%}",
                "regressions": len(self.regressions),
            },
            "regressions": [
                {
                    "trace_id": result.trace_id,
                    "domain": result.domain,
                    "reason": result.failure_reason,
                }
                for result in self.regressions
            ],
            "duration_ms": self.duration_ms,
        }

    def to_markdown(self) -> str:
        """Render a markdown report for humans."""
        lines = [
            "# Golden Trace Regression Report",
            "",
            f"**Report ID:** {self.report_id}",
            f"**Date:** {self.started_at.isoformat()}",
            "",
            "## Summary",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Total Traces | {self.total_traces} |",
            f"| Passed | {self.passed} |",
            f"| Failed | {self.failed} |",
            f"| Success Rate | {self.success_rate:.1%} |",
            f"| Regressions | {len(self.regressions)} |",
            f"| Duration | {self.duration_ms}ms |",
            "",
        ]

        if self.regressions:
            lines.extend(["## Regressions", ""])
            for result in self.regressions:
                lines.extend(
                    [
                        f"### {result.trace_id}",
                        f"- Domain: {result.domain}",
                        f"- Version: {result.trace_version}",
                        f"- Reason: {result.failure_reason}",
                        "",
                    ],
                )

        if self.errors:
            lines.extend(["## Errors", ""])
            lines.extend(f"- {error['trace_id']}: {error['error']}" for error in self.errors)
            lines.append("")

        return "\n".join(lines)
