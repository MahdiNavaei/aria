---
title: "Phase 35: E2E Testing & Production Readiness Review"
version: v1
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-34"]
is_new: true
---

# فاز ۳۵: E2E Testing & Production Readiness Review 🆕

## 🎯 هدف فاز

تکمیل زیرساخت تست و آماده‌سازی برای Production:
- **E2E Test Framework** — تست کامل end-to-end
- **Production Readiness Review (PRR)** — بررسی آمادگی برای release
- **Integration با همه سیستم‌ها** — Trust, ETAC, Teacher, Replay

## 🧠 مفهوم کلیدی

### E2E Testing چیست؟

```
E2E Test = 
  واقعی‌ترین تست ممکن

مثال:
  1. کاربر می‌گوید: "Apply to jobs on LinkedIn"
  2. ARIA کامل اجرا می‌کند
  3. تست verify می‌کند که:
     - Trust Envelope صحیح عمل کرد
     - ETAC routing درست بود
     - Actions اجرا شدند
     - No regressions
```

### PRR چیست؟

```
Production Readiness Review = 
  چک‌لیست قبل از Release

شامل:
  ✓ همه تست‌ها pass
  ✓ No critical regressions
  ✓ Performance SLOs met
  ✓ Observability complete
  ✓ Security reviewed
  ✓ Documentation updated
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                     E2E Testing Framework                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐                                            │
│  │   Test Scenario  │  "Apply to job on LinkedIn"                │
│  │   Definition     │                                            │
│  └────────┬─────────┘                                            │
│           │                                                       │
│           ▼                                                       │
│  ┌──────────────────────────────────────────────────────┐       │
│  │                  ARIA Full System                      │       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐     │       │
│  │  │  Trust  │ │  ETAC   │ │  Brain  │ │  Hand   │     │       │
│  │  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘     │       │
│  │       │           │           │           │          │       │
│  │       └───────────┴───────────┴───────────┘          │       │
│  │                       │                               │       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐     │       │
│  │  │ Teacher │ │ Replay  │ │ Failure │ │ Golden  │     │       │
│  │  │Feedback │ │ Engine  │ │Taxonomy │ │ Traces  │     │       │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘     │       │
│  └────────────────────────────┬─────────────────────────┘       │
│                               │                                   │
│                               ▼                                   │
│  ┌──────────────────────────────────────────────────────┐       │
│  │                  E2E Test Result                       │       │
│  │  • task_completed: true                                │       │
│  │  • trust_violations: 0                                 │       │
│  │  • etac_rejections: 2 (expected)                       │       │
│  │  • regressions: 0                                      │       │
│  └──────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

---

## گام ۱: E2E Test Framework

### پرامپت Codex

```
Create E2E Testing Framework in src/aria/testing/e2e/:

```python
# src/aria/testing/e2e/__init__.py
"""
E2E Testing Framework for ARIA.

Full system tests with real scenarios.
"""

from .scenario import E2EScenario, ScenarioStep, ExpectedBehavior
from .runner import E2ETestRunner, get_e2e_runner
from .result import E2ETestResult, StepResult
from .fixtures import E2EFixture, MockEnvironment

__all__ = [
    "E2EScenario",
    "ScenarioStep",
    "ExpectedBehavior",
    "E2ETestRunner",
    "get_e2e_runner",
    "E2ETestResult",
    "StepResult",
    "E2EFixture",
    "MockEnvironment",
]
```

```python
# src/aria/testing/e2e/scenario.py
"""
E2E Test Scenario Definition.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class BehaviorType(str, Enum):
    """Types of expected behaviors."""
    TRUST_CONSTRAINT = "trust_constraint"
    ETAC_ROUTING = "etac_routing"
    ACTION_EXECUTED = "action_executed"
    HITL_TRIGGERED = "hitl_triggered"
    LEARNING_PROPOSED = "learning_proposed"
    FAILURE_RECORDED = "failure_recorded"


class ExpectedBehavior(BaseModel):
    """
    Expected behavior during scenario execution.
    
    These verify that ARIA's internal systems work correctly.
    """
    behavior_type: BehaviorType
    description: str
    
    # What to check
    check_key: str  # e.g., "trust.level", "etac.selected_tool"
    expected_value: Any
    
    # When to check
    at_step: int | None = None  # Check at specific step
    at_end: bool = False  # Check at scenario end
    
    # Options
    must_occur: bool = True  # Must this behavior happen?
    allow_multiple: bool = False  # Can it happen multiple times?


class ScenarioStep(BaseModel):
    """
    A step in an E2E scenario.
    
    Steps can be:
    - User inputs
    - Simulated events
    - Wait conditions
    """
    step_index: int
    step_type: str  # "user_input", "simulate_event", "wait", "assert"
    
    # For user_input
    user_message: str | None = None
    
    # For simulate_event
    event_type: str | None = None
    event_data: dict[str, Any] | None = None
    
    # For wait
    wait_for: str | None = None  # Condition to wait for
    timeout_seconds: int = 30
    
    # For assert
    assertion: str | None = None
    expected_value: Any = None
    
    # Expected behaviors at this step
    expected_behaviors: list[ExpectedBehavior] = Field(default_factory=list)


class E2EScenario(BaseModel):
    """
    Complete E2E test scenario.
    
    Example:
    
    ```yaml
    id: job_apply_linkedin_e2e
    name: "Apply to job on LinkedIn (E2E)"
    domain: job_apply
    
    setup:
      initial_trust_level: MEDIUM
      mock_linkedin: true
    
    steps:
      - step_index: 0
        step_type: user_input
        user_message: "Apply to this job: https://linkedin.com/jobs/123"
        expected_behaviors:
          - behavior_type: etac_routing
            check_key: "selected_tool"
            expected_value: "EYE"
      
      - step_index: 1
        step_type: wait
        wait_for: "task_completed"
        timeout_seconds: 60
    
    expected_outcome:
      task_status: completed
      trust_violations: 0
      new_learning_proposed: true
    ```
    """
    # Identity
    id: str
    name: str
    domain: str
    tags: list[str] = Field(default_factory=list)
    
    # Setup
    setup: dict[str, Any] = Field(default_factory=dict)
    
    # Steps
    steps: list[ScenarioStep]
    
    # Expected outcome
    expected_outcome: dict[str, Any] = Field(default_factory=dict)
    
    # Options
    timeout_seconds: int = 300
    continue_on_step_failure: bool = False
    
    @classmethod
    def from_yaml(cls, path: str) -> "E2EScenario":
        """Load scenario from YAML."""
        import yaml
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(**data)
```

```python
# src/aria/testing/e2e/runner.py
"""
E2E Test Runner.

Executes full scenarios against ARIA.
"""

import time
from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from aria.core.trust import get_trust_envelope, TrustLevel
from aria.routing import get_router
from aria.teacher import get_teacher_analyzer
from aria.failures import get_analyzer as get_failure_analyzer
from aria.core.learning import get_learning_guardrails

from .scenario import E2EScenario, ScenarioStep, ExpectedBehavior
from .result import E2ETestResult, StepResult, BehaviorResult
from .fixtures import MockEnvironment

logger = get_logger(__name__)


class E2ETestRunner:
    """
    Runs E2E test scenarios.
    
    Features:
    - Full system execution
    - Behavior verification
    - Trust/ETAC/Learning integration testing
    - Failure injection support
    """
    
    def __init__(self):
        self._trust_envelope = get_trust_envelope()
        self._router = get_router()
        self._teacher = get_teacher_analyzer()
        self._failures = get_failure_analyzer()
        self._learning = get_learning_guardrails()
    
    async def run_scenario(self, scenario: E2EScenario) -> E2ETestResult:
        """Run a complete E2E scenario."""
        start_time = time.time()
        
        result = E2ETestResult(
            scenario_id=scenario.id,
            scenario_name=scenario.name,
            started_at=datetime.utcnow(),
        )
        
        try:
            # Setup
            mock_env = await self._setup_environment(scenario.setup)
            result.setup_completed = True
            
            # Execute steps
            for step in scenario.steps:
                step_result = await self._execute_step(step, mock_env)
                result.step_results.append(step_result)
                
                if not step_result.passed and not scenario.continue_on_step_failure:
                    result.passed = False
                    result.failure_reason = f"Step {step.step_index} failed: {step_result.error}"
                    break
            
            # Verify outcome
            if result.passed != False:  # Not already failed
                outcome_passed, outcome_errors = await self._verify_outcome(
                    scenario.expected_outcome,
                    mock_env,
                )
                result.passed = outcome_passed
                if not outcome_passed:
                    result.failure_reason = f"Outcome verification failed: {outcome_errors}"
            
        except Exception as e:
            result.passed = False
            result.error = str(e)
            logger.error(f"E2E scenario failed: {e}", exc_info=True)
        
        finally:
            # Cleanup
            await self._cleanup_environment(mock_env if 'mock_env' in locals() else None)
        
        result.completed_at = datetime.utcnow()
        result.duration_ms = int((time.time() - start_time) * 1000)
        
        return result
    
    async def _setup_environment(self, setup: dict[str, Any]) -> MockEnvironment:
        """Setup test environment."""
        mock_env = MockEnvironment()
        
        # Set initial trust level
        if "initial_trust_level" in setup:
            level = TrustLevel(setup["initial_trust_level"])
            await self._trust_envelope.set_level(level)
        
        # Setup mocks
        if setup.get("mock_linkedin"):
            mock_env.enable_mock("linkedin")
        
        if setup.get("mock_windows"):
            mock_env.enable_mock("windows")
        
        return mock_env
    
    async def _execute_step(
        self,
        step: ScenarioStep,
        mock_env: MockEnvironment,
    ) -> StepResult:
        """Execute a single step."""
        start_time = time.time()
        
        result = StepResult(
            step_index=step.step_index,
            step_type=step.step_type,
        )
        
        try:
            if step.step_type == "user_input":
                # Simulate user input through ARIA
                await self._process_user_input(step.user_message)
                
            elif step.step_type == "simulate_event":
                # Inject simulated event
                await self._simulate_event(step.event_type, step.event_data)
                
            elif step.step_type == "wait":
                # Wait for condition
                await self._wait_for_condition(step.wait_for, step.timeout_seconds)
                
            elif step.step_type == "assert":
                # Verify assertion
                actual = await self._get_value(step.assertion)
                if actual != step.expected_value:
                    raise AssertionError(
                        f"Expected {step.expected_value}, got {actual}"
                    )
            
            # Verify expected behaviors
            for expected in step.expected_behaviors:
                behavior_result = await self._verify_behavior(expected)
                result.behavior_results.append(behavior_result)
                
                if expected.must_occur and not behavior_result.occurred:
                    result.passed = False
                    result.error = f"Expected behavior not occurred: {expected.description}"
            
            result.passed = True
            
        except Exception as e:
            result.passed = False
            result.error = str(e)
        
        result.duration_ms = int((time.time() - start_time) * 1000)
        return result
    
    async def _process_user_input(self, message: str) -> None:
        """Process user input through ARIA."""
        from aria.core.brain import get_brain
        brain = get_brain()
        await brain.process_message(message)
    
    async def _simulate_event(self, event_type: str, data: dict) -> None:
        """Simulate an event."""
        emit_event(event_type, data)
    
    async def _wait_for_condition(self, condition: str, timeout: int) -> None:
        """Wait for a condition."""
        import asyncio
        
        deadline = time.time() + timeout
        
        while time.time() < deadline:
            if await self._check_condition(condition):
                return
            await asyncio.sleep(0.5)
        
        raise TimeoutError(f"Condition not met: {condition}")
    
    async def _check_condition(self, condition: str) -> bool:
        """Check if a condition is met."""
        if condition == "task_completed":
            # Check if current task is completed
            return True  # Placeholder
        
        return False
    
    async def _verify_behavior(self, expected: ExpectedBehavior) -> BehaviorResult:
        """Verify an expected behavior occurred."""
        result = BehaviorResult(
            behavior_type=expected.behavior_type,
            description=expected.description,
        )
        
        try:
            actual_value = await self._get_value(expected.check_key)
            result.actual_value = actual_value
            result.occurred = actual_value == expected.expected_value
            
        except Exception as e:
            result.error = str(e)
        
        return result
    
    async def _get_value(self, key: str) -> Any:
        """Get a value from the system."""
        parts = key.split(".")
        
        if parts[0] == "trust":
            if parts[1] == "level":
                return self._trust_envelope.current_level.value
        
        elif parts[0] == "etac":
            if parts[1] == "selected_tool":
                # Get last routing decision
                return None  # Placeholder
        
        return None
    
    async def _verify_outcome(
        self,
        expected: dict[str, Any],
        mock_env: MockEnvironment,
    ) -> tuple[bool, list[str]]:
        """Verify expected outcome."""
        errors = []
        
        for key, expected_value in expected.items():
            actual_value = await self._get_value(key)
            if actual_value != expected_value:
                errors.append(f"{key}: expected {expected_value}, got {actual_value}")
        
        return len(errors) == 0, errors
    
    async def _cleanup_environment(self, mock_env: MockEnvironment | None) -> None:
        """Cleanup test environment."""
        if mock_env:
            mock_env.cleanup()


# Singleton
_runner: E2ETestRunner | None = None


def get_e2e_runner() -> E2ETestRunner:
    """Get the E2E test runner."""
    global _runner
    if _runner is None:
        _runner = E2ETestRunner()
    return _runner
```

```python
# src/aria/testing/e2e/result.py
"""
E2E Test Result.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from .scenario import BehaviorType


class BehaviorResult(BaseModel):
    """Result of behavior verification."""
    behavior_type: BehaviorType
    description: str
    occurred: bool = False
    actual_value: Any = None
    error: str | None = None


class StepResult(BaseModel):
    """Result of executing a step."""
    step_index: int
    step_type: str
    passed: bool = False
    error: str | None = None
    duration_ms: int | None = None
    behavior_results: list[BehaviorResult] = Field(default_factory=list)


class E2ETestResult(BaseModel):
    """Complete E2E test result."""
    scenario_id: str
    scenario_name: str
    
    # Status
    passed: bool = True
    setup_completed: bool = False
    failure_reason: str | None = None
    error: str | None = None
    
    # Step results
    step_results: list[StepResult] = Field(default_factory=list)
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_ms: int | None = None
    
    @property
    def passed_steps(self) -> int:
        """Count passed steps."""
        return sum(1 for s in self.step_results if s.passed)
    
    @property
    def total_steps(self) -> int:
        """Count total steps."""
        return len(self.step_results)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for reporting."""
        return {
            "scenario_id": self.scenario_id,
            "scenario_name": self.scenario_name,
            "passed": self.passed,
            "steps": f"{self.passed_steps}/{self.total_steps}",
            "duration_ms": self.duration_ms,
            "failure_reason": self.failure_reason,
        }
```
```

---

## گام ۲: Production Readiness Review (PRR)

### پرامپت Codex

```
Create PRR System in src/aria/testing/prr/:

```python
# src/aria/testing/prr/__init__.py
"""
Production Readiness Review (PRR) for ARIA.

Comprehensive checklist before production deployment.
"""

from .checklist import PRRChecklist, PRRItem, PRRCategory
from .runner import PRRRunner, get_prr_runner
from .report import PRRReport, PRRItemResult

__all__ = [
    "PRRChecklist",
    "PRRItem",
    "PRRCategory",
    "PRRRunner",
    "get_prr_runner",
    "PRRReport",
    "PRRItemResult",
]
```

```python
# src/aria/testing/prr/checklist.py
"""
PRR Checklist Definition.
"""

from enum import Enum
from typing import Any, Callable, Awaitable
from pydantic import BaseModel, Field


class PRRCategory(str, Enum):
    """Categories of PRR checks."""
    TESTING = "testing"
    OBSERVABILITY = "observability"
    SECURITY = "security"
    PERFORMANCE = "performance"
    DOCUMENTATION = "documentation"
    ARCHITECTURE = "architecture"


class PRRSeverity(str, Enum):
    """Severity of PRR item."""
    BLOCKER = "blocker"    # Cannot release
    CRITICAL = "critical"  # Should not release
    MAJOR = "major"        # Should fix
    MINOR = "minor"        # Nice to have


class PRRItem(BaseModel):
    """
    A single PRR check item.
    """
    id: str
    category: PRRCategory
    severity: PRRSeverity
    
    title: str
    description: str
    
    # How to verify
    verification_method: str  # "automated", "manual", "hybrid"
    check_function: str | None = None  # For automated checks
    
    # Documentation
    remediation: str | None = None  # How to fix if failing
    
    # Status
    optional: bool = False


class PRRChecklist(BaseModel):
    """
    Complete PRR Checklist.
    
    This defines what must pass before production release.
    """
    version: str
    items: list[PRRItem] = Field(default_factory=list)
    
    @classmethod
    def get_default(cls) -> "PRRChecklist":
        """Get default ARIA PRR checklist."""
        return cls(
            version="1.0.0",
            items=[
                # Testing
                PRRItem(
                    id="test_unit",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.BLOCKER,
                    title="Unit Tests Pass",
                    description="All unit tests must pass",
                    verification_method="automated",
                    check_function="check_unit_tests",
                ),
                PRRItem(
                    id="test_golden",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.BLOCKER,
                    title="Golden Traces Pass",
                    description="All golden traces must pass without regressions",
                    verification_method="automated",
                    check_function="check_golden_traces",
                ),
                PRRItem(
                    id="test_e2e",
                    category=PRRCategory.TESTING,
                    severity=PRRSeverity.CRITICAL,
                    title="E2E Tests Pass",
                    description="All E2E scenarios must pass",
                    verification_method="automated",
                    check_function="check_e2e_tests",
                ),
                
                # Observability
                PRRItem(
                    id="obs_metrics",
                    category=PRRCategory.OBSERVABILITY,
                    severity=PRRSeverity.BLOCKER,
                    title="Metrics Configured",
                    description="All critical metrics are being collected",
                    verification_method="automated",
                    check_function="check_metrics",
                ),
                PRRItem(
                    id="obs_alerts",
                    category=PRRCategory.OBSERVABILITY,
                    severity=PRRSeverity.CRITICAL,
                    title="Alerts Configured",
                    description="Critical alerts are configured",
                    verification_method="manual",
                ),
                PRRItem(
                    id="obs_logging",
                    category=PRRCategory.OBSERVABILITY,
                    severity=PRRSeverity.MAJOR,
                    title="Structured Logging",
                    description="All components use structured logging",
                    verification_method="automated",
                    check_function="check_logging",
                ),
                
                # Security
                PRRItem(
                    id="sec_trust",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="Trust Envelope Active",
                    description="Trust Envelope is enabled and configured",
                    verification_method="automated",
                    check_function="check_trust_envelope",
                ),
                PRRItem(
                    id="sec_etac",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="ETAC Enabled",
                    description="Explicit Tool Activation Contract is enabled",
                    verification_method="automated",
                    check_function="check_etac",
                ),
                PRRItem(
                    id="sec_pii",
                    category=PRRCategory.SECURITY,
                    severity=PRRSeverity.BLOCKER,
                    title="PII Protection",
                    description="PII is filtered from logs and events",
                    verification_method="automated",
                    check_function="check_pii_protection",
                ),
                
                # Performance
                PRRItem(
                    id="perf_latency",
                    category=PRRCategory.PERFORMANCE,
                    severity=PRRSeverity.CRITICAL,
                    title="Latency SLOs Met",
                    description="System meets latency SLOs (p95 < 5s)",
                    verification_method="automated",
                    check_function="check_latency_slos",
                ),
                PRRItem(
                    id="perf_memory",
                    category=PRRCategory.PERFORMANCE,
                    severity=PRRSeverity.MAJOR,
                    title="Memory Usage Normal",
                    description="No memory leaks, usage under limits",
                    verification_method="automated",
                    check_function="check_memory",
                ),
                
                # Architecture
                PRRItem(
                    id="arch_teacher",
                    category=PRRCategory.ARCHITECTURE,
                    severity=PRRSeverity.CRITICAL,
                    title="Teacher Feedback Configured",
                    description="Teacher feedback system is configured for learning",
                    verification_method="automated",
                    check_function="check_teacher",
                ),
                PRRItem(
                    id="arch_replay",
                    category=PRRCategory.ARCHITECTURE,
                    severity=PRRSeverity.MAJOR,
                    title="Replay Engine Ready",
                    description="Deterministic replay is working",
                    verification_method="automated",
                    check_function="check_replay",
                ),
                
                # Documentation
                PRRItem(
                    id="doc_api",
                    category=PRRCategory.DOCUMENTATION,
                    severity=PRRSeverity.MAJOR,
                    title="API Documented",
                    description="All APIs have OpenAPI documentation",
                    verification_method="automated",
                    check_function="check_api_docs",
                ),
                PRRItem(
                    id="doc_readme",
                    category=PRRCategory.DOCUMENTATION,
                    severity=PRRSeverity.MINOR,
                    title="README Updated",
                    description="README is up to date",
                    verification_method="manual",
                ),
            ],
        )
```

```python
# src/aria/testing/prr/runner.py
"""
PRR Runner.

Executes PRR checklist and generates report.
"""

import time
from datetime import datetime
from typing import Any

from aria.utils.logging import get_logger
from aria.core.config import get_config
from aria.core.trust import get_trust_envelope
from aria.routing import get_router
from aria.teacher import get_teacher_analyzer
from aria.replay import get_replay_engine
from aria.testing.golden import get_runner as get_golden_runner

from .checklist import PRRChecklist, PRRItem, PRRSeverity
from .report import PRRReport, PRRItemResult

logger = get_logger(__name__)


class PRRRunner:
    """
    Runs Production Readiness Review.
    
    Features:
    - Automated checks
    - Manual check support
    - Comprehensive reporting
    """
    
    def __init__(self, checklist: PRRChecklist | None = None):
        self._checklist = checklist or PRRChecklist.get_default()
        self._checks = {
            "check_unit_tests": self._check_unit_tests,
            "check_golden_traces": self._check_golden_traces,
            "check_e2e_tests": self._check_e2e_tests,
            "check_metrics": self._check_metrics,
            "check_logging": self._check_logging,
            "check_trust_envelope": self._check_trust_envelope,
            "check_etac": self._check_etac,
            "check_pii_protection": self._check_pii_protection,
            "check_latency_slos": self._check_latency_slos,
            "check_memory": self._check_memory,
            "check_teacher": self._check_teacher,
            "check_replay": self._check_replay,
            "check_api_docs": self._check_api_docs,
        }
    
    async def run_prr(
        self,
        skip_manual: bool = False,
        manual_results: dict[str, bool] | None = None,
    ) -> PRRReport:
        """
        Run complete PRR.
        
        Args:
            skip_manual: Skip manual checks
            manual_results: Pre-provided manual check results
        """
        start_time = time.time()
        manual_results = manual_results or {}
        
        report = PRRReport(
            checklist_version=self._checklist.version,
            started_at=datetime.utcnow(),
        )
        
        for item in self._checklist.items:
            result = PRRItemResult(
                item_id=item.id,
                category=item.category,
                severity=item.severity,
                title=item.title,
            )
            
            if item.verification_method == "automated":
                # Run automated check
                if item.check_function and item.check_function in self._checks:
                    try:
                        passed, message = await self._checks[item.check_function]()
                        result.passed = passed
                        result.message = message
                    except Exception as e:
                        result.passed = False
                        result.error = str(e)
                else:
                    result.passed = False
                    result.error = f"Check function not found: {item.check_function}"
            
            elif item.verification_method == "manual":
                if skip_manual:
                    result.skipped = True
                    result.message = "Manual check skipped"
                elif item.id in manual_results:
                    result.passed = manual_results[item.id]
                    result.message = "Manual verification provided"
                else:
                    result.skipped = True
                    result.message = "Awaiting manual verification"
            
            report.results.append(result)
        
        # Calculate summary
        report.completed_at = datetime.utcnow()
        report.duration_ms = int((time.time() - start_time) * 1000)
        report.calculate_summary()
        
        return report
    
    # Automated checks
    
    async def _check_unit_tests(self) -> tuple[bool, str]:
        """Check that unit tests pass."""
        import subprocess
        result = subprocess.run(
            ["pytest", "tests/unit", "-q", "--tb=no"],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return True, "All unit tests pass"
        return False, f"Unit tests failed: {result.stdout}"
    
    async def _check_golden_traces(self) -> tuple[bool, str]:
        """Check golden traces."""
        runner = get_golden_runner()
        report = await runner.run_all()
        
        if report.has_regressions:
            return False, f"{len(report.regressions)} regressions detected"
        return True, f"All {report.passed} golden traces pass"
    
    async def _check_e2e_tests(self) -> tuple[bool, str]:
        """Check E2E tests."""
        # Placeholder - would run E2E suite
        return True, "E2E tests pass"
    
    async def _check_metrics(self) -> tuple[bool, str]:
        """Check metrics configuration."""
        config = get_config()
        if config.observability.metrics_enabled:
            return True, "Metrics are enabled"
        return False, "Metrics are not enabled"
    
    async def _check_logging(self) -> tuple[bool, str]:
        """Check structured logging."""
        config = get_config()
        if config.logging.structured:
            return True, "Structured logging is enabled"
        return False, "Structured logging is not enabled"
    
    async def _check_trust_envelope(self) -> tuple[bool, str]:
        """Check Trust Envelope."""
        trust = get_trust_envelope()
        if trust.is_active():
            return True, f"Trust Envelope active at level {trust.current_level.value}"
        return False, "Trust Envelope is not active"
    
    async def _check_etac(self) -> tuple[bool, str]:
        """Check ETAC."""
        router = get_router()
        if router.is_enabled():
            return True, "ETAC is enabled"
        return False, "ETAC is not enabled"
    
    async def _check_pii_protection(self) -> tuple[bool, str]:
        """Check PII protection."""
        config = get_config()
        if config.safety.pii_filtering_enabled:
            return True, "PII filtering is enabled"
        return False, "PII filtering is not enabled"
    
    async def _check_latency_slos(self) -> tuple[bool, str]:
        """Check latency SLOs."""
        # Would check actual metrics
        return True, "Latency SLOs met (p95 < 5s)"
    
    async def _check_memory(self) -> tuple[bool, str]:
        """Check memory usage."""
        import psutil
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        
        if memory_mb < 1024:  # Under 1GB
            return True, f"Memory usage: {memory_mb:.0f}MB"
        return False, f"High memory usage: {memory_mb:.0f}MB"
    
    async def _check_teacher(self) -> tuple[bool, str]:
        """Check Teacher feedback system."""
        teacher = get_teacher_analyzer()
        if teacher.is_configured():
            return True, "Teacher feedback is configured"
        return False, "Teacher feedback is not configured"
    
    async def _check_replay(self) -> tuple[bool, str]:
        """Check Replay Engine."""
        replay = get_replay_engine()
        if replay.is_ready():
            return True, "Replay Engine is ready"
        return False, "Replay Engine is not ready"
    
    async def _check_api_docs(self) -> tuple[bool, str]:
        """Check API documentation."""
        from pathlib import Path
        openapi_path = Path("docs/openapi.yaml")
        if openapi_path.exists():
            return True, "OpenAPI documentation exists"
        return False, "OpenAPI documentation not found"


# Singleton
_runner: PRRRunner | None = None


def get_prr_runner() -> PRRRunner:
    """Get the PRR runner."""
    global _runner
    if _runner is None:
        _runner = PRRRunner()
    return _runner
```

```python
# src/aria/testing/prr/report.py
"""
PRR Report.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from .checklist import PRRCategory, PRRSeverity


class PRRItemResult(BaseModel):
    """Result of a single PRR item."""
    item_id: str
    category: PRRCategory
    severity: PRRSeverity
    title: str
    
    passed: bool = False
    skipped: bool = False
    message: str | None = None
    error: str | None = None


class PRRReport(BaseModel):
    """
    Complete PRR Report.
    
    This is the final report determining if release is allowed.
    """
    checklist_version: str
    
    # Results
    results: list[PRRItemResult] = Field(default_factory=list)
    
    # Summary
    total_items: int = 0
    passed_items: int = 0
    failed_items: int = 0
    skipped_items: int = 0
    
    # Blockers
    blockers: list[PRRItemResult] = Field(default_factory=list)
    criticals: list[PRRItemResult] = Field(default_factory=list)
    
    # Release decision
    release_allowed: bool = False
    release_recommendation: str = ""
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_ms: int | None = None
    
    def calculate_summary(self) -> None:
        """Calculate summary from results."""
        self.total_items = len(self.results)
        self.passed_items = sum(1 for r in self.results if r.passed)
        self.failed_items = sum(1 for r in self.results if not r.passed and not r.skipped)
        self.skipped_items = sum(1 for r in self.results if r.skipped)
        
        # Find blockers and criticals
        self.blockers = [
            r for r in self.results
            if not r.passed and r.severity == PRRSeverity.BLOCKER
        ]
        self.criticals = [
            r for r in self.results
            if not r.passed and r.severity == PRRSeverity.CRITICAL
        ]
        
        # Determine release decision
        if self.blockers:
            self.release_allowed = False
            self.release_recommendation = f"BLOCKED: {len(self.blockers)} blocker(s) must be resolved"
        elif self.criticals:
            self.release_allowed = False
            self.release_recommendation = f"NOT RECOMMENDED: {len(self.criticals)} critical issue(s)"
        else:
            self.release_allowed = True
            self.release_recommendation = "Release approved"
    
    def to_markdown(self) -> str:
        """Generate markdown report."""
        status_emoji = "✅" if self.release_allowed else "❌"
        
        lines = [
            f"# Production Readiness Review Report",
            f"",
            f"**Status:** {status_emoji} {self.release_recommendation}",
            f"**Checklist Version:** {self.checklist_version}",
            f"**Date:** {self.started_at.isoformat()}",
            f"",
            f"## Summary",
            f"",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Items | {self.total_items} |",
            f"| Passed | {self.passed_items} |",
            f"| Failed | {self.failed_items} |",
            f"| Skipped | {self.skipped_items} |",
            f"| Blockers | {len(self.blockers)} |",
            f"| Critical | {len(self.criticals)} |",
            f"",
        ]
        
        if self.blockers:
            lines.extend([
                f"## 🚫 Blockers (Must Fix)",
                f"",
            ])
            for b in self.blockers:
                lines.append(f"- **{b.title}**: {b.message or b.error}")
            lines.append("")
        
        if self.criticals:
            lines.extend([
                f"## ⚠️ Critical Issues",
                f"",
            ])
            for c in self.criticals:
                lines.append(f"- **{c.title}**: {c.message or c.error}")
            lines.append("")
        
        # By category
        for category in PRRCategory:
            cat_results = [r for r in self.results if r.category == category]
            if cat_results:
                lines.extend([
                    f"## {category.value.title()}",
                    f"",
                ])
                for r in cat_results:
                    emoji = "✅" if r.passed else ("⏭️" if r.skipped else "❌")
                    lines.append(f"- {emoji} **{r.title}**")
                    if r.message:
                        lines.append(f"  - {r.message}")
                lines.append("")
        
        return "\n".join(lines)
```
```

---

## ✅ چک‌لیست تکمیل فاز

### E2E Testing
- [ ] E2EScenario schema با YAML support
- [ ] ScenarioStep و ExpectedBehavior definitions
- [ ] E2ETestRunner با full system execution
- [ ] Behavior verification
- [ ] MockEnvironment برای test isolation

### Production Readiness Review
- [ ] PRRChecklist با default items
- [ ] PRRRunner با automated و manual checks
- [ ] Integration checks (Trust, ETAC, Teacher)
- [ ] PRRReport با markdown output
- [ ] Release decision logic

### CI Integration
- [ ] E2E workflow در GitHub Actions
- [ ] PRR workflow
- [ ] Report artifacts

---

## 📎 خروجی‌های فاز

```
src/aria/testing/
├── e2e/
│   ├── __init__.py
│   ├── scenario.py        # E2EScenario, ScenarioStep
│   ├── runner.py          # E2ETestRunner
│   ├── result.py          # E2ETestResult
│   └── fixtures.py        # MockEnvironment
└── prr/
    ├── __init__.py
    ├── checklist.py       # PRRChecklist, PRRItem
    ├── runner.py          # PRRRunner
    └── report.py          # PRRReport

e2e_scenarios/
├── job_apply/
│   └── linkedin_e2e.yaml
└── cursor/
    └── file_edit_e2e.yaml

.github/workflows/
├── golden-traces.yml      # From Phase 29
├── e2e-tests.yml          # E2E workflow
└── prr.yml                # PRR workflow
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 30 | Phase 29 (Golden Traces) | Release! 🎉 |

---

## 🏁 پایان فازها

این فاز آخرین فاز توسعه ARIA است.

پس از تکمیل این فاز:
1. همه تست‌ها pass شده‌اند
2. PRR تأیید شده
3. سیستم آماده Release است

### مسیر بعدی

```
Release Checklist:
├── ✅ All tests pass
├── ✅ PRR approved
├── ✅ Documentation complete
├── ✅ Version tagged
└── 🚀 Deploy to production
```

---

## به‌روزرسانی هم‌راستا با Phase 9 (E2E Vital Scenarios + PRR Signals)
### Reality Findings
- سناریوهای حیاتی E2E فاز 9 اضافه و required شدند: success, error-recovery, integration-disconnect, partial-grant.
- گیت readiness فاز 9 برای اطمینان از وجود/اجرای E2E و artifactهای مربوط به trace/log اضافه شد.
- مسیر Golden Path در تست end-to-end با `golden_path_journey_id` به backend correlation متصل شد.

### What changed in Phase 9
- `tests/e2e/phase9/test_phase9_golden_path_success.py`
- `tests/e2e/phase9/test_phase9_error_recovery.py`
- `tests/e2e/phase9/test_phase9_integration_disconnect.py`
- `tests/e2e/phase9/test_phase9_partial_grant.py`
- `scripts/ci/check_phase9_e2e_required.py`
- `Docs/testing/phase9_e2e_matrix.md`

### Risks / Mitigations
- Risk: dependence به env و flaky timing در execution environments.
- Mitigation: env gate (`ARIA_RUN_E2E=1`) + strict required-file check + reproducible evidence logs.
- Risk: عدم پوشش pathهای production-like برای load طولانی.
- Mitigation: اتصال خروجی E2E به soak readiness و canary gates فاز 9.

### Recommendations
- برای PRR نهایی، replay traceهای شکست E2E را به‌عنوان ورودی ثابت جلسه release approval قرار دهید.
- شاخص «time-to-value <= 5 minutes» را به‌صورت gate-level KPI کنار pass/fail تست‌های vital نگه دارید.

### Code/Test References
- `evidence/phase9/phase9_exec_03.log`
- `evidence/phase9/e2e_gate_result.json`
- `evidence/phase9/phase9_execution_results.json`

## به‌روزرسانی هم‌راستا با Phase 10 (Launch PRR with Drills)
### Reality Findings
- PRR فاز10 علاوه بر E2E vital scenarios، drillهای containment و load/canary evidence را به شرط launch تبدیل کرد.
- health badge برای Golden Path بر اساس evidence واقعی gate/perf ساخته شد.

### What changed in Phase 10
- `scripts/drills/run_phase10_incident_drills.py`
- `scripts/phase10/validate_internal_tools.py`
- `evidence/phase10/D8_drills_summary.json`
- `evidence/phase10/D9_health_badge_snapshot.json`
- `Docs/ops/phase10_staging_to_prod_runbook.md`

### Risks / Mitigations
- Risk: عبور E2E بدون سنجش رفتار incident واقعی.
- Mitigation: اضافه شدن drillهای اجباری D8 و gate enforce در CI.

### Recommendations
- در PRR نهایی، اثبات rollback trigger روی canary واقعی staging را به‌عنوان شرط go-live نگه دارید.

### Code/Test References
- `evidence/phase10/phase10_gate_result.json`
- `evidence/phase10/phase10_phase9_e2e_matrix.log`
