"""E2E testing framework for ARIA."""

from aria.testing.e2e.fixtures import E2EFixture, MockEnvironment
from aria.testing.e2e.result import BehaviorResult, E2ETestResult, StepResult
from aria.testing.e2e.runner import E2ETestRunner, get_e2e_runner
from aria.testing.e2e.scenario import E2EScenario, ExpectedBehavior, ScenarioStep

__all__ = [
    "BehaviorResult",
    "E2EFixture",
    "E2EScenario",
    "E2ETestResult",
    "E2ETestRunner",
    "ExpectedBehavior",
    "MockEnvironment",
    "ScenarioStep",
    "StepResult",
    "get_e2e_runner",
]
