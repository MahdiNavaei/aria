"""PRR report models."""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from aria.testing.prr.checklist import PRRCategory, PRRSeverity


class PRRItemResult(BaseModel):
    """Result of one PRR checklist item."""

    item_id: str
    category: PRRCategory
    severity: PRRSeverity
    title: str
    passed: bool = False
    skipped: bool = False
    message: str | None = None
    error: str | None = None


class PRRReport(BaseModel):
    """Final production readiness report."""

    checklist_version: str
    results: list[PRRItemResult] = Field(default_factory=list)

    total_items: int = 0
    passed_items: int = 0
    failed_items: int = 0
    skipped_items: int = 0

    blockers: list[PRRItemResult] = Field(default_factory=list)
    criticals: list[PRRItemResult] = Field(default_factory=list)

    release_allowed: bool = False
    release_recommendation: str = ""

    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int | None = None

    def calculate_summary(self) -> None:
        """Compute summary counters and release decision."""
        self.total_items = len(self.results)
        self.passed_items = sum(1 for item in self.results if item.passed)
        self.failed_items = sum(1 for item in self.results if not item.passed and not item.skipped)
        self.skipped_items = sum(1 for item in self.results if item.skipped)

        self.blockers = [
            item
            for item in self.results
            if not item.passed and not item.skipped and item.severity == PRRSeverity.BLOCKER
        ]
        self.criticals = [
            item
            for item in self.results
            if not item.passed and not item.skipped and item.severity == PRRSeverity.CRITICAL
        ]

        if self.blockers:
            self.release_allowed = False
            self.release_recommendation = (
                f"BLOCKED: {len(self.blockers)} blocker issue(s) must be resolved."
            )
            return

        if self.criticals:
            self.release_allowed = False
            self.release_recommendation = (
                f"NOT RECOMMENDED: {len(self.criticals)} critical issue(s) remain."
            )
            return

        self.release_allowed = True
        self.release_recommendation = "APPROVED: release gate passed."

    def to_markdown(self) -> str:
        """Render the report as markdown."""
        lines = [
            "# Production Readiness Review Report",
            "",
            f"- Checklist version: `{self.checklist_version}`",
            f"- Status: **{'PASS' if self.release_allowed else 'FAIL'}**",
            f"- Recommendation: {self.release_recommendation}",
            "",
            "## Summary",
            "",
            "| Metric | Value |",
            "|---|---:|",
            f"| Total | {self.total_items} |",
            f"| Passed | {self.passed_items} |",
            f"| Failed | {self.failed_items} |",
            f"| Skipped | {self.skipped_items} |",
            f"| Blockers | {len(self.blockers)} |",
            f"| Critical | {len(self.criticals)} |",
            "",
        ]

        categories = list(PRRCategory)
        for category in categories:
            category_items = [item for item in self.results if item.category == category]
            if not category_items:
                continue
            lines.extend([f"## {category.value.title()}", ""])
            for item in category_items:
                if item.skipped:
                    status = "SKIP"
                elif item.passed:
                    status = "PASS"
                else:
                    status = "FAIL"
                detail = item.message or item.error or ""
                lines.append(f"- [{status}] **{item.title}** {detail}".rstrip())
            lines.append("")

        return "\n".join(lines)
