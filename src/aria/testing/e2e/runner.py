"""Scenario runner for ARIA E2E testing."""

from __future__ import annotations

import inspect
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from aria.core.learning import get_learning_guardrails
from aria.core.trust import TrustLevel, get_trust_envelope
from aria.testing.e2e.fixtures import MockEnvironment
from aria.testing.e2e.result import BehaviorResult, E2ETestResult, StepResult
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.testing.e2e.scenario import E2EScenario, ExpectedBehavior, ScenarioStep

logger = get_logger(__name__)

MessageHandler = Callable[[str, MockEnvironment], Awaitable[None] | None]


class E2ETestRunner:
    """Executes E2E scenarios against a controlled environment."""

    def __init__(self, message_handler: MessageHandler | None = None) -> None:
        """Initialize runner dependencies and optional input handler."""
        self._message_handler = message_handler
        self._trust_envelope = get_trust_envelope()
        self._learning_guardrails = get_learning_guardrails()

    async def run_scenario(self, scenario: E2EScenario) -> E2ETestResult:
        """Run an entire E2E scenario."""
        start = time.time()
        result = E2ETestResult(
            scenario_id=scenario.id,
            scenario_name=scenario.name,
            started_at=datetime.now(UTC),
        )

        env: MockEnvironment | None = None
        try:
            env = await self._setup_environment(scenario)
            result.setup_completed = True

            for step in scenario.steps:
                step_result = await self._execute_step(step, env, scenario)
                result.step_results.append(step_result)
                if not step_result.passed and not scenario.continue_on_step_failure:
                    result.passed = False
                    result.failure_reason = (
                        f"Step {step.step_index} failed: {step_result.error or 'unknown error'}"
                    )
                    break

            if result.passed:
                at_end_checks = [
                    behavior
                    for step in scenario.steps
                    for behavior in step.expected_behaviors
                    if behavior.at_end
                ]
                for expected in at_end_checks:
                    behavior_result = await self._verify_behavior(expected, env)
                    if expected.must_occur and not behavior_result.occurred:
                        result.passed = False
                        result.failure_reason = (
                            f"Expected end behavior not observed: {expected.description}"
                        )
                        break

            if result.passed:
                outcome_ok, errors = self._verify_expected_outcome(
                    scenario.expected_outcome,
                    env,
                )
                result.passed = outcome_ok
                result.outcome_errors = errors
                if not outcome_ok:
                    result.failure_reason = "Expected outcome verification failed"

        except Exception as exc:
            result.passed = False
            result.error = str(exc)
            logger.exception(
                "E2E scenario execution failed",
                scenario_id=scenario.id,
                error=str(exc),
            )
        finally:
            await self._cleanup_environment(env)
            result.completed_at = datetime.now(UTC)
            result.duration_ms = int((time.time() - start) * 1000)

        return result

    async def _setup_environment(self, scenario: E2EScenario) -> MockEnvironment:
        env = MockEnvironment()
        env.set_value("scenario.id", value=scenario.id)
        env.set_value("scenario.domain", value=scenario.domain)
        env.set_value("setup", value=scenario.setup)

        trust_level = scenario.setup.get("initial_trust_level")
        if isinstance(trust_level, str):
            parsed_level = TrustLevel(trust_level.lower())
            self._trust_envelope.state.record_level_change(parsed_level)
        env.set_value("trust.level", value=self._trust_envelope.level.value)

        for key, value in scenario.setup.items():
            if key.startswith("mock_") and value:
                env.enable_mock(key.replace("mock_", ""))

        extra_state = scenario.setup.get("state")
        if isinstance(extra_state, dict):
            for key, value in extra_state.items():
                if isinstance(key, str):
                    env.set_value(key, value=value)

        return env

    async def _cleanup_environment(self, env: MockEnvironment | None) -> None:
        _ = env

    async def _execute_step(
        self,
        step: ScenarioStep,
        env: MockEnvironment,
        scenario: E2EScenario,
    ) -> StepResult:
        start = time.time()
        result = StepResult(step_index=step.step_index, step_type=step.step_type, passed=True)

        try:
            if step.step_type == "user_input":
                await self._process_user_input(step, env, scenario)
            elif step.step_type == "simulate_event":
                self._simulate_event(step, env)
            elif step.step_type == "wait":
                await self._wait_for_condition(step, env)
            elif step.step_type == "assert":
                self._assert_step(step, env)
            else:
                self._raise_unknown_step_type(step.step_type)

            for expected in step.expected_behaviors:
                if expected.at_end:
                    continue
                if expected.at_step is not None and expected.at_step != step.step_index:
                    continue
                behavior_result = await self._verify_behavior(expected, env)
                result.behavior_results.append(behavior_result)
                if expected.must_occur and not behavior_result.occurred:
                    result.passed = False
                    result.error = f"Expected behavior not observed: {expected.description}"

        except Exception as exc:  # noqa: BLE001
            result.passed = False
            result.error = str(exc)

        result.duration_ms = int((time.time() - start) * 1000)
        return result

    async def _process_user_input(
        self,
        step: ScenarioStep,
        env: MockEnvironment,
        scenario: E2EScenario,
    ) -> None:
        if not step.user_message:
            msg = "user_input step requires user_message"
            raise ValueError(msg)

        env.set_value("last_user_message", value=step.user_message)
        messages, exists = env.get_value("messages")
        if not exists or not isinstance(messages, list):
            messages = []
            env.set_value("messages", value=messages)
        messages.append(step.user_message)
        env.set_value("user_input_processed", value=True)

        if self._message_handler is not None:
            maybe_awaitable = self._message_handler(step.user_message, env)
            if inspect.isawaitable(maybe_awaitable):
                await maybe_awaitable
            return

        if not scenario.setup.get("run_real_brain"):
            return

        from aria.core.brain import get_brain  # noqa: PLC0415

        brain = await get_brain()
        session_id = f"e2e-{uuid4().hex[:8]}"
        final_state = await brain.run(
            goal=step.user_message,
            domain=scenario.domain,
            session_id=session_id,
            user_id="e2e",
        )
        env.set_value("brain.final_state", value=final_state)
        task_status = str(final_state.get("task_status", "")).lower()
        env.set_value("task_completed", value="completed" in task_status)

    def _simulate_event(self, step: ScenarioStep, env: MockEnvironment) -> None:
        if not step.event_type:
            msg = "simulate_event step requires event_type"
            raise ValueError(msg)
        payload = step.event_data or {}
        env.emit_event(step.event_type, payload)

        if isinstance(payload.get("state_updates"), dict):
            for key, value in payload["state_updates"].items():
                if isinstance(key, str):
                    env.set_value(key, value=value)

        if step.event_type in {"task_completed", "task.completed"}:
            env.set_value("task_completed", value=True)

    async def _wait_for_condition(self, step: ScenarioStep, env: MockEnvironment) -> None:
        if not step.wait_for:
            msg = "wait step requires wait_for"
            raise ValueError(msg)
        await env.wait_for_condition(step.wait_for, step.timeout_seconds)

    def _assert_step(self, step: ScenarioStep, env: MockEnvironment) -> None:
        if not step.assertion:
            msg = "assert step requires assertion"
            raise ValueError(msg)
        actual, exists = env.get_value(step.assertion)
        if not exists:
            msg = f"Assertion key not found: {step.assertion}"
            raise AssertionError(msg)
        if actual != step.expected_value:
            msg = f"Expected {step.expected_value!r}, got {actual!r}"
            raise AssertionError(msg)

    async def _verify_behavior(
        self,
        expected: ExpectedBehavior,
        env: MockEnvironment,
    ) -> BehaviorResult:
        actual, exists = self._read_value(expected.check_key, env)
        occurred = False

        if exists:
            if expected.expected_value is None:
                occurred = True
            elif expected.allow_multiple and isinstance(actual, list):
                occurred = expected.expected_value in actual
            else:
                occurred = actual == expected.expected_value

        passed = occurred if expected.must_occur else True
        return BehaviorResult(
            expected=expected,
            occurred=occurred,
            passed=passed,
            actual_value=actual,
        )

    def _read_value(self, key: str, env: MockEnvironment) -> tuple[Any, bool]:
        if key == "trust.level":
            return self._trust_envelope.level.value, True
        if key == "learning.active_count":
            return len(self._learning_guardrails.get_active_items()), True
        return env.get_value(key)

    def _verify_expected_outcome(
        self,
        expected_outcome: dict[str, Any],
        env: MockEnvironment,
    ) -> tuple[bool, list[str]]:
        if not expected_outcome:
            return True, []

        errors: list[str] = []
        for key, expected in expected_outcome.items():
            actual, exists = self._read_value(key, env)
            if not exists:
                errors.append(f"Missing key: {key}")
                continue
            if actual != expected:
                errors.append(f"Mismatch for {key}: expected {expected!r}, got {actual!r}")
        return len(errors) == 0, errors

    @staticmethod
    def _raise_unknown_step_type(step_type: str) -> None:
        msg = f"Unknown step type: {step_type}"
        raise ValueError(msg)


_runner: E2ETestRunner | None = None


def get_e2e_runner() -> E2ETestRunner:
    """Return process-level E2E runner singleton."""
    global _runner  # noqa: PLW0603
    if _runner is None:
        _runner = E2ETestRunner()
    return _runner
