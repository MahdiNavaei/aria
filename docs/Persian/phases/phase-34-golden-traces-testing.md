---
title: "Phase 34: Golden Traces & Regression Testing"
version: v1
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-18", "phase-31", "phase-33"]
enables: ["phase-35"]
is_new: true
---

# فاز ۳۴: Golden Traces & Regression Testing 🆕

## 🎯 هدف فاز

پیاده‌سازی **Golden Traces** — سیستم تست regression بر اساس trace های موفق:
- **Golden Trace Definition** — تعریف trace های طلایی برای تست
- **Golden Trace Runner** — اجرای trace ها در CI
- **Version Control** — نسخه‌بندی trace ها با کد
- **Regression Detection** — تشخیص تغییرات ناخواسته

## 🧠 مفهوم کلیدی

### Golden Trace چیست؟

```
Golden Trace = 
  یک اجرای موفق + 
  Teacher Approved + 
  نسخه‌بندی شده با کد

مثال:
  golden_traces/
  └── job_apply/
      └── linkedin_easy_apply.yaml
          ├── version: "1.2.0"
          ├── min_compatible_version: "1.0.0"
          ├── steps: [...]
          └── expected_outcomes: [...]
```

### چرا Golden Traces مهم است؟

```
بدون Golden Traces:
  "کد را تغییر دادم، کار می‌کند... فکر می‌کنم؟ 🤷"

با Golden Traces:
  1. اجرای trace های طلایی در CI
  2. مقایسه با نتایج مورد انتظار
  3. تشخیص خودکار regression
  4. جلوگیری از deploy کد خراب
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                     Golden Traces System                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐    ┌──────────────────┐                   │
│  │  Golden Trace    │    │     CI/CD        │                   │
│  │   Repository     │    │   Integration    │                   │
│  │  (version ctrl)  │    │                  │                   │
│  └────────┬─────────┘    └────────┬─────────┘                   │
│           │                       │                              │
│           └───────────┬───────────┘                              │
│                       ▼                                          │
│         ┌─────────────────────────────────────┐                  │
│         │         Golden Trace Runner          │                  │
│         │  • Load traces                       │                  │
│         │  • Execute with Replay Engine        │                  │
│         │  • Compare outcomes                  │                  │
│         │  • Generate report                   │                  │
│         └─────────────────┬───────────────────┘                  │
│                           │                                       │
│           ┌───────────────┼───────────────┐                      │
│           ▼               ▼               ▼                      │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐             │
│  │   Replay     │ │  Outcome     │ │   Report     │             │
│  │   Engine     │ │  Comparator  │ │  Generator   │             │
│  └──────────────┘ └──────────────┘ └──────────────┘             │
│                                                                   │
│  Output:                                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  RegressionReport                                        │    │
│  │  • total_traces: 15                                      │    │
│  │  • passed: 14                                            │    │
│  │  • failed: 1                                             │    │
│  │  • regressions: [...]                                    │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۸ (Replay Engine) تکمیل شده باشد
python -c "from aria.replay import get_replay_engine; print('Replay OK')"

# ✅ فاز ۲۷ (Brain-Hand) تکمیل شده باشد
python -c "from aria.core.hand import HandExecutor; print('Hand OK')"
```

---

## گام ۱: Golden Trace Schema

### پرامپت Codex

```
Create Golden Traces system in src/aria/testing/golden/:

```python
# src/aria/testing/golden/__init__.py
"""
Golden Traces for ARIA.

Version-controlled execution traces for regression testing.
"""

from .trace import GoldenTrace, TraceStep, ExpectedOutcome
from .repository import GoldenTraceRepository, get_repository
from .runner import GoldenTraceRunner, get_runner
from .report import RegressionReport, TraceResult

__all__ = [
    "GoldenTrace",
    "TraceStep",
    "ExpectedOutcome",
    "GoldenTraceRepository",
    "get_repository",
    "GoldenTraceRunner",
    "get_runner",
    "RegressionReport",
    "TraceResult",
]
```

```python
# src/aria/testing/golden/trace.py
"""
Golden Trace Schema.

Defines the structure of a golden trace.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
import yaml


class OutcomeType(str, Enum):
    """Types of expected outcomes."""
    TASK_COMPLETED = "task_completed"
    STATE_REACHED = "state_reached"
    DATA_EXTRACTED = "data_extracted"
    ACTION_PERFORMED = "action_performed"


class ExpectedOutcome(BaseModel):
    """
    Expected outcome for a golden trace.
    
    Used to verify that replay produces correct results.
    """
    outcome_type: OutcomeType
    description: str
    
    # Verification
    verification_key: str  # What to check
    expected_value: Any    # What to expect
    tolerance: float = 0.0 # Acceptable variance (for numeric values)
    
    # Matching
    exact_match: bool = False  # Require exact match?
    contains: str | None = None  # Check if result contains this


class TraceStep(BaseModel):
    """
    A single step in a golden trace.
    
    Simplified version of StepRecord for testing purposes.
    """
    step_index: int
    capability: str
    parameters: dict[str, Any]
    
    # Expected
    expected_success: bool = True
    expected_duration_ms_max: int | None = None
    
    # Verification
    verify_observation: bool = True
    observation_checks: list[dict[str, Any]] = Field(default_factory=list)


class GoldenTrace(BaseModel):
    """
    A golden trace for regression testing.
    
    Golden traces are:
    - Version-controlled with code
    - Teacher-approved
    - Used for CI/CD regression testing
    
    Example YAML:
    
    ```yaml
    id: linkedin_easy_apply_v1
    version: "1.2.0"
    min_compatible_version: "1.0.0"
    domain: job_apply
    description: "Apply to a job on LinkedIn using Easy Apply"
    
    steps:
      - step_index: 0
        capability: web.navigate
        parameters:
          url: "https://linkedin.com/jobs"
        expected_success: true
      
      - step_index: 1
        capability: web.click
        parameters:
          uiref_id: "search_button"
        expected_success: true
    
    expected_outcomes:
      - outcome_type: task_completed
        description: "Job application submitted"
        verification_key: "task_status"
        expected_value: "completed"
    ```
    """
    # Identity
    id: str
    version: str  # Semantic version
    min_compatible_version: str | None = None
    
    # Metadata
    domain: str  # job_apply, cursor, desktop
    description: str
    tags: list[str] = Field(default_factory=list)
    
    # Approval
    teacher_approved: bool = False
    teacher_feedback_id: str | None = None
    approved_at: datetime | None = None
    approved_by: str | None = None
    
    # Steps
    steps: list[TraceStep]
    
    # Expected outcomes
    expected_outcomes: list[ExpectedOutcome]
    
    # Configuration
    timeout_seconds: int = 300
    allow_partial_success: bool = False
    
    # Source trace
    source_trace_id: str | None = None
    
    @classmethod
    def from_yaml(cls, path: str) -> "GoldenTrace":
        """Load golden trace from YAML file."""
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(**data)
    
    def to_yaml(self, path: str) -> None:
        """Save golden trace to YAML file."""
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(self.model_dump(), f, allow_unicode=True)
    
    def is_compatible_with(self, version: str) -> bool:
        """Check if trace is compatible with given version."""
        if not self.min_compatible_version:
            return True
        
        # Simple version comparison
        from packaging import version as pkg_version
        return pkg_version.parse(version) >= pkg_version.parse(self.min_compatible_version)
```
```

---

## گام ۲: Golden Trace Repository

### پرامپت Codex

```
Create Golden Trace Repository in src/aria/testing/golden/repository.py:

```python
"""
Golden Trace Repository.

Manages storage and retrieval of golden traces.
"""

import os
from pathlib import Path
from typing import List

from aria.utils.logging import get_logger
from aria.core.config import get_config
from .trace import GoldenTrace

logger = get_logger(__name__)


class GoldenTraceRepository:
    """
    Repository for golden traces.
    
    Features:
    - Load traces from filesystem
    - Filter by domain, tags
    - Version compatibility checking
    """
    
    def __init__(self, base_path: str | None = None):
        config = get_config()
        self._base_path = Path(base_path or config.testing.golden_traces_path)
        self._traces: dict[str, GoldenTrace] = {}
        self._loaded = False
    
    def load_all(self) -> int:
        """
        Load all golden traces from repository.
        
        Returns number of traces loaded.
        """
        count = 0
        
        for yaml_file in self._base_path.rglob("*.yaml"):
            try:
                trace = GoldenTrace.from_yaml(str(yaml_file))
                self._traces[trace.id] = trace
                count += 1
                logger.debug(f"Loaded golden trace: {trace.id}")
            except Exception as e:
                logger.error(f"Failed to load {yaml_file}: {e}")
        
        self._loaded = True
        logger.info(f"Loaded {count} golden traces")
        return count
    
    def get(self, trace_id: str) -> GoldenTrace | None:
        """Get a specific golden trace."""
        if not self._loaded:
            self.load_all()
        return self._traces.get(trace_id)
    
    def list_all(self) -> List[GoldenTrace]:
        """List all golden traces."""
        if not self._loaded:
            self.load_all()
        return list(self._traces.values())
    
    def filter_by_domain(self, domain: str) -> List[GoldenTrace]:
        """Filter traces by domain."""
        return [t for t in self.list_all() if t.domain == domain]
    
    def filter_by_tags(self, tags: List[str]) -> List[GoldenTrace]:
        """Filter traces by tags (any match)."""
        return [
            t for t in self.list_all()
            if any(tag in t.tags for tag in tags)
        ]
    
    def filter_teacher_approved(self) -> List[GoldenTrace]:
        """Get only teacher-approved traces."""
        return [t for t in self.list_all() if t.teacher_approved]
    
    def get_compatible(self, version: str) -> List[GoldenTrace]:
        """Get traces compatible with given version."""
        return [t for t in self.list_all() if t.is_compatible_with(version)]
    
    def add_trace(self, trace: GoldenTrace) -> None:
        """Add a new golden trace."""
        self._traces[trace.id] = trace
        
        # Save to filesystem
        domain_path = self._base_path / trace.domain
        domain_path.mkdir(parents=True, exist_ok=True)
        
        file_path = domain_path / f"{trace.id}.yaml"
        trace.to_yaml(str(file_path))
        
        logger.info(f"Added golden trace: {trace.id}")
    
    def promote_from_execution(
        self,
        trace_id: str,
        version: str,
        teacher_feedback_id: str | None = None,
    ) -> GoldenTrace | None:
        """
        Promote an execution trace to golden trace.
        
        This is how new golden traces are created from
        successful, teacher-approved executions.
        """
        from aria.core.artifacts.schemas.trace_store import get_trace_store
        
        trace_store = get_trace_store()
        execution_trace = trace_store.get(trace_id)
        
        if not execution_trace:
            logger.error(f"Execution trace not found: {trace_id}")
            return None
        
        # Convert to golden trace
        steps = [
            TraceStep(
                step_index=i,
                capability=step.action.get("capability", "unknown") if step.action else "unknown",
                parameters=step.action.get("parameters", {}) if step.action else {},
                expected_success=step.status == "completed",
            )
            for i, step in enumerate(execution_trace.steps)
        ]
        
        golden = GoldenTrace(
            id=f"golden_{trace_id}_{version}",
            version=version,
            domain=execution_trace.domain or "generic",
            description=f"Promoted from execution {trace_id}",
            steps=steps,
            expected_outcomes=[
                ExpectedOutcome(
                    outcome_type=OutcomeType.TASK_COMPLETED,
                    description="Task completed successfully",
                    verification_key="status",
                    expected_value="completed",
                )
            ],
            source_trace_id=trace_id,
            teacher_approved=teacher_feedback_id is not None,
            teacher_feedback_id=teacher_feedback_id,
        )
        
        self.add_trace(golden)
        return golden


# Singleton
_repository: GoldenTraceRepository | None = None


def get_repository() -> GoldenTraceRepository:
    """Get the golden trace repository."""
    global _repository
    if _repository is None:
        _repository = GoldenTraceRepository()
    return _repository
```
```

---

## گام ۳: Golden Trace Runner

### پرامپت Codex

```
Create Golden Trace Runner in src/aria/testing/golden/runner.py:

```python
"""
Golden Trace Runner.

Executes golden traces for regression testing.
"""

import time
from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.replay import get_replay_engine, ReplayConfiguration, ReplayMode
from .trace import GoldenTrace, ExpectedOutcome
from .repository import get_repository
from .report import RegressionReport, TraceResult, OutcomeResult

logger = get_logger(__name__)


class GoldenTraceRunner:
    """
    Runs golden traces for regression testing.
    
    Integrates with:
    - Replay Engine: For deterministic execution
    - Report Generator: For CI-friendly output
    
    Usage:
        runner = get_runner()
        
        # Run all golden traces
        report = await runner.run_all()
        
        # Run specific domain
        report = await runner.run_domain("job_apply")
        
        # Run single trace
        result = await runner.run_trace("linkedin_easy_apply_v1")
    """
    
    def __init__(self):
        self._repository = get_repository()
        self._replay_engine = get_replay_engine()
    
    async def run_all(
        self,
        version: str | None = None,
        teacher_approved_only: bool = True,
    ) -> RegressionReport:
        """
        Run all golden traces.
        
        Args:
            version: Only run traces compatible with this version
            teacher_approved_only: Only run teacher-approved traces
        
        Returns:
            RegressionReport with all results
        """
        traces = self._repository.list_all()
        
        # Filter
        if version:
            traces = [t for t in traces if t.is_compatible_with(version)]
        
        if teacher_approved_only:
            traces = [t for t in traces if t.teacher_approved]
        
        return await self._run_traces(traces)
    
    async def run_domain(self, domain: str) -> RegressionReport:
        """Run all golden traces for a domain."""
        traces = self._repository.filter_by_domain(domain)
        return await self._run_traces(traces)
    
    async def run_trace(self, trace_id: str) -> TraceResult:
        """Run a single golden trace."""
        trace = self._repository.get(trace_id)
        if not trace:
            raise ValueError(f"Golden trace not found: {trace_id}")
        
        return await self._execute_trace(trace)
    
    async def _run_traces(self, traces: list[GoldenTrace]) -> RegressionReport:
        """Run multiple traces and generate report."""
        start_time = time.time()
        
        report = RegressionReport(
            total_traces=len(traces),
            started_at=datetime.utcnow(),
        )
        
        for trace in traces:
            try:
                result = await self._execute_trace(trace)
                report.results.append(result)
                
                if result.passed:
                    report.passed += 1
                else:
                    report.failed += 1
                    if result.is_regression:
                        report.regressions.append(result)
                        
            except Exception as e:
                logger.error(f"Failed to run trace {trace.id}: {e}")
                report.errors.append({
                    "trace_id": trace.id,
                    "error": str(e),
                })
                report.failed += 1
        
        report.completed_at = datetime.utcnow()
        report.duration_ms = int((time.time() - start_time) * 1000)
        
        emit_event("golden.run_completed", {
            "total": report.total_traces,
            "passed": report.passed,
            "failed": report.failed,
            "regressions": len(report.regressions),
        })
        
        return report
    
    async def _execute_trace(self, trace: GoldenTrace) -> TraceResult:
        """Execute a single golden trace."""
        start_time = time.time()
        
        result = TraceResult(
            trace_id=trace.id,
            trace_version=trace.version,
            domain=trace.domain,
            started_at=datetime.utcnow(),
        )
        
        try:
            # Use Replay Engine if we have source trace
            if trace.source_trace_id:
                replay_result = await self._replay_engine.replay(trace.source_trace_id)
                
                result.replay_match_rate = replay_result.match_rate
                
                if not replay_result.success:
                    result.passed = False
                    result.failure_reason = f"Replay diverged: {replay_result.first_divergence}"
                    result.is_regression = True
                    return result
            
            # Verify expected outcomes
            outcome_results = await self._verify_outcomes(trace)
            result.outcome_results = outcome_results
            
            # Check if all outcomes passed
            result.passed = all(o.passed for o in outcome_results)
            
            if not result.passed:
                failed_outcomes = [o for o in outcome_results if not o.passed]
                result.failure_reason = f"Failed outcomes: {[o.outcome.description for o in failed_outcomes]}"
                result.is_regression = True
            
        except Exception as e:
            result.passed = False
            result.failure_reason = str(e)
            result.error = str(e)
        
        result.completed_at = datetime.utcnow()
        result.duration_ms = int((time.time() - start_time) * 1000)
        
        return result
    
    async def _verify_outcomes(
        self,
        trace: GoldenTrace,
    ) -> list[OutcomeResult]:
        """Verify expected outcomes."""
        results = []
        
        for outcome in trace.expected_outcomes:
            result = OutcomeResult(outcome=outcome)
            
            try:
                actual_value = await self._get_actual_value(outcome)
                result.actual_value = actual_value
                
                # Compare
                result.passed = self._compare_values(
                    expected=outcome.expected_value,
                    actual=actual_value,
                    exact_match=outcome.exact_match,
                    tolerance=outcome.tolerance,
                    contains=outcome.contains,
                )
                
            except Exception as e:
                result.passed = False
                result.error = str(e)
            
            results.append(result)
        
        return results
    
    async def _get_actual_value(self, outcome: ExpectedOutcome) -> Any:
        """Get actual value for outcome verification."""
        # This would query the system state based on verification_key
        # For now, placeholder
        return None
    
    def _compare_values(
        self,
        expected: Any,
        actual: Any,
        exact_match: bool,
        tolerance: float,
        contains: str | None,
    ) -> bool:
        """Compare expected vs actual values."""
        if exact_match:
            return expected == actual
        
        if contains and isinstance(actual, str):
            return contains in actual
        
        if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            return abs(expected - actual) <= tolerance
        
        return expected == actual


# Singleton
_runner: GoldenTraceRunner | None = None


def get_runner() -> GoldenTraceRunner:
    """Get the golden trace runner."""
    global _runner
    if _runner is None:
        _runner = GoldenTraceRunner()
    return _runner
```
```

---

## گام ۴: Regression Report

### پرامپت Codex

```
Create Report in src/aria/testing/golden/report.py:

```python
"""
Regression Report for Golden Traces.

CI-friendly reporting of test results.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from .trace import ExpectedOutcome


class OutcomeResult(BaseModel):
    """Result of a single outcome verification."""
    outcome: ExpectedOutcome
    passed: bool = False
    actual_value: Any = None
    error: str | None = None


class TraceResult(BaseModel):
    """Result of running a single golden trace."""
    trace_id: str
    trace_version: str
    domain: str
    
    # Status
    passed: bool = False
    is_regression: bool = False
    
    # Details
    failure_reason: str | None = None
    error: str | None = None
    
    # Replay info
    replay_match_rate: float | None = None
    
    # Outcome results
    outcome_results: list[OutcomeResult] = Field(default_factory=list)
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_ms: int | None = None


class RegressionReport(BaseModel):
    """
    Complete regression test report.
    
    Suitable for:
    - CI/CD pipelines
    - Human review
    - Dashboard display
    """
    # Identity
    report_id: str = Field(default_factory=lambda: f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
    
    # Summary
    total_traces: int
    passed: int = 0
    failed: int = 0
    
    # Details
    results: list[TraceResult] = Field(default_factory=list)
    regressions: list[TraceResult] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_ms: int | None = None
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_traces == 0:
            return 0.0
        return self.passed / self.total_traces
    
    @property
    def has_regressions(self) -> bool:
        """Check if there are regressions."""
        return len(self.regressions) > 0
    
    def to_ci_format(self) -> dict[str, Any]:
        """Format for CI systems (GitHub Actions, etc.)."""
        return {
            "success": self.passed == self.total_traces,
            "summary": {
                "total": self.total_traces,
                "passed": self.passed,
                "failed": self.failed,
                "success_rate": f"{self.success_rate:.1%}",
                "regressions": len(self.regressions),
            },
            "regressions": [
                {
                    "trace_id": r.trace_id,
                    "domain": r.domain,
                    "reason": r.failure_reason,
                }
                for r in self.regressions
            ],
            "duration_ms": self.duration_ms,
        }
    
    def to_markdown(self) -> str:
        """Generate markdown report."""
        lines = [
            f"# Golden Trace Regression Report",
            f"",
            f"**Report ID:** {self.report_id}",
            f"**Date:** {self.started_at.isoformat()}",
            f"",
            f"## Summary",
            f"",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Traces | {self.total_traces} |",
            f"| Passed | {self.passed} |",
            f"| Failed | {self.failed} |",
            f"| Success Rate | {self.success_rate:.1%} |",
            f"| Regressions | {len(self.regressions)} |",
            f"| Duration | {self.duration_ms}ms |",
            f"",
        ]
        
        if self.regressions:
            lines.extend([
                f"## ⚠️ Regressions",
                f"",
            ])
            for r in self.regressions:
                lines.extend([
                    f"### {r.trace_id}",
                    f"- **Domain:** {r.domain}",
                    f"- **Version:** {r.trace_version}",
                    f"- **Reason:** {r.failure_reason}",
                    f"",
                ])
        
        if self.errors:
            lines.extend([
                f"## ❌ Errors",
                f"",
            ])
            for e in self.errors:
                lines.append(f"- **{e['trace_id']}:** {e['error']}")
        
        return "\n".join(lines)
```
```

---

## گام ۵: CI Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/golden-traces.yml
name: Golden Trace Regression Tests

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  golden-traces:
    runs-on: windows-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -e .
      
      - name: Run Golden Traces
        run: |
          python -m aria.testing.golden.cli run-all --ci
        env:
          ARIA_ENV: test
      
      - name: Upload Report
        uses: actions/upload-artifact@v4
        with:
          name: golden-trace-report
          path: reports/golden-traces-*.md
      
      - name: Check for Regressions
        run: |
          python -m aria.testing.golden.cli check-regressions
```

### CLI for Golden Traces

```python
# src/aria/testing/golden/cli.py
"""
CLI for Golden Trace operations.
"""

import asyncio
import click
import sys

from .runner import get_runner
from .repository import get_repository


@click.group()
def cli():
    """Golden Trace CLI."""
    pass


@cli.command()
@click.option("--domain", default=None, help="Filter by domain")
@click.option("--ci", is_flag=True, help="CI mode (exit code on failure)")
@click.option("--output", default="reports/golden-traces.md", help="Output file")
def run_all(domain: str | None, ci: bool, output: str):
    """Run all golden traces."""
    async def _run():
        runner = get_runner()
        
        if domain:
            report = await runner.run_domain(domain)
        else:
            report = await runner.run_all()
        
        # Write report
        with open(output, "w") as f:
            f.write(report.to_markdown())
        
        click.echo(f"Report written to {output}")
        
        if ci and report.has_regressions:
            click.echo(f"❌ {len(report.regressions)} regressions detected!")
            sys.exit(1)
        
        click.echo(f"✅ All {report.passed}/{report.total_traces} traces passed")
    
    asyncio.run(_run())


@cli.command()
def check_regressions():
    """Check if last run had regressions."""
    # Read last report and check
    pass


if __name__ == "__main__":
    cli()
```

---

## ✅ چک‌لیست تکمیل فاز

- [ ] GoldenTrace schema با version control
- [ ] TraceStep و ExpectedOutcome schemas
- [ ] GoldenTraceRepository برای load/save
- [ ] promote_from_execution برای ایجاد golden traces
- [ ] GoldenTraceRunner با Replay Engine integration
- [ ] Outcome verification logic
- [ ] RegressionReport با CI format و Markdown
- [ ] CLI برای اجرای tests
- [ ] GitHub Actions workflow

---

## 📎 خروجی‌های فاز

```
src/aria/testing/golden/
├── __init__.py
├── trace.py              # GoldenTrace, TraceStep, ExpectedOutcome
├── repository.py         # GoldenTraceRepository
├── runner.py             # GoldenTraceRunner
├── report.py             # RegressionReport
└── cli.py                # CLI commands

golden_traces/
├── job_apply/
│   └── linkedin_easy_apply.yaml
├── cursor/
│   └── open_file.yaml
└── desktop/
    └── excel_write.yaml

.github/workflows/
└── golden-traces.yml     # CI workflow
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 34 | Phase 18 (Replay Engine) | Phase 35 (E2E Testing) |
| | Phase 31 (Brain↔Hand) | |
| | Phase 33 (CI Governance) | |

---

## ➡️ فاز بعدی

[Phase 35: E2E Testing & PRR](phase-35-e2e-prr.md)

## Reality Findings (Phase 7)
- Golden trace testing از حالت طراحی به اجرای واقعی منتقل شد و به eval harness فاز 7 متصل شد.
- baseline manifest، replay hash، trace manifest و CI gates همزمان فعال‌اند.

## What changed in Phase 7
- کد اجرایی:
  - `src/aria/eval_harness/runner.py`
  - `src/aria/eval_harness/replay.py`
  - `src/aria/eval_harness/reporting.py`
- داده‌ها:
  - `evals/golden/traces/*.json`
  - `evals/golden/baseline_manifest.json`
  - `evals/golden/expected_metrics.json`
- CI:
  - `.github/workflows/phase7_evaluation_harness_gates.yml`

## Risks / Mitigations (Phase 7)
- ریسک: replay fixture drift و mismatch دیرهنگام.
  - کنترل: `check_phase7_deterministic_replay.py` + artifact diff.
- ریسک: flaky golden coverage.
  - کنترل: deterministic seed + cache + replay fixture hashing.

## Evidence (Phase 7)
- Unit/Integration/E2E: `15 + 4 + 1` پاس.
- replay gate: PASS با دو hash matched.
- golden suite fast gate: PASS در اجرای مستقیم و workflow.
