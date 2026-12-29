from __future__ import annotations

import textwrap

import pytest

from aria.testing.e2e import E2EScenario, E2ETestRunner
from aria.testing.e2e.scenario import BehaviorType, ExpectedBehavior, ScenarioStep


def test_e2e_scenario_from_yaml(tmp_path) -> None:
    yaml_path = tmp_path / "scenario.yaml"
    yaml_path.write_text(
        textwrap.dedent(
            """
            id: sample_e2e
            name: Sample E2E
            domain: job_apply
            steps:
              - step_index: 1
                step_type: wait
                wait_for: task_completed
              - step_index: 0
                step_type: user_input
                user_message: hello
            """,
        ).strip(),
        encoding="utf-8",
    )

    scenario = E2EScenario.from_yaml(yaml_path)
    assert scenario.id == "sample_e2e"
    assert [step.step_index for step in scenario.steps] == [0, 1]


@pytest.mark.asyncio
async def test_e2e_runner_success() -> None:
    scenario = E2EScenario(
        id="ok",
        name="success scenario",
        domain="job_apply",
        steps=[
            ScenarioStep(
                step_index=0,
                step_type="user_input",
                user_message="apply to role",
                expected_behaviors=[
                    ExpectedBehavior(
                        behavior_type=BehaviorType.ACTION_EXECUTED,
                        description="input processed",
                        check_key="user_input_processed",
                        expected_value=True,
                    ),
                ],
            ),
            ScenarioStep(
                step_index=1,
                step_type="simulate_event",
                event_type="task_completed",
                event_data={"state_updates": {"task_completed": True}},
            ),
            ScenarioStep(
                step_index=2,
                step_type="wait",
                wait_for="task_completed",
                timeout_seconds=1,
            ),
        ],
        expected_outcome={"task_completed": True},
    )

    result = await E2ETestRunner().run_scenario(scenario)
    assert result.passed is True
    assert result.setup_completed is True
    assert len(result.step_results) == 3


@pytest.mark.asyncio
async def test_e2e_runner_reports_behavior_failure() -> None:
    scenario = E2EScenario(
        id="behavior_fail",
        name="behavior fail",
        domain="job_apply",
        steps=[
            ScenarioStep(
                step_index=0,
                step_type="user_input",
                user_message="start",
                expected_behaviors=[
                    ExpectedBehavior(
                        behavior_type=BehaviorType.ETAC_ROUTING,
                        description="etac key should exist",
                        check_key="etac.selected_tool",
                        expected_value="eye",
                    ),
                ],
            ),
        ],
    )

    result = await E2ETestRunner().run_scenario(scenario)
    assert result.passed is False
    assert "Expected behavior not observed" in (result.failure_reason or "")
