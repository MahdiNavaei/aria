from __future__ import annotations

from aria.core.brain.graph import after_reasoner, should_continue
from aria.core.brain.state import Plan, Step, StepStatus, TaskStatus, create_initial_state


def _state(**overrides):
    state = create_initial_state(
        session_id="phase1-state-machine",
        user_id="phase1",
        goal="state machine exhaustion",
        domain="job_apply",
    )
    state.update(overrides)
    return state


def test_should_continue_routes_terminal_states_to_end() -> None:
    for status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
        route = should_continue(_state(task_status=status))
        assert route == "end"


def test_should_continue_routes_waiting_human_to_hitl_when_not_automation() -> None:
    route = should_continue(_state(task_status=TaskStatus.WAITING_HUMAN, automation_mode=False))
    assert route == "hitl"


def test_should_continue_routes_hitl_request_to_hitl() -> None:
    route = should_continue(_state(task_status=TaskStatus.EXECUTING, hitl_request={"request_id": "r1"}, automation_mode=False))
    assert route == "hitl"


def test_should_continue_routes_plan_none_to_planner() -> None:
    route = should_continue(_state(task_status=TaskStatus.EXECUTING, plan=None))
    assert route == "planner"


def test_should_continue_routes_complete_plan_to_end() -> None:
    plan = Plan(
        plan_id="p-1",
        goal="x",
        steps=[
            Step(
                step_id="s-1",
                action="done",
                capability="noop",
                parameters={},
                status=StepStatus.COMPLETED,
            ),
        ],
    )
    route = should_continue(_state(task_status=TaskStatus.EXECUTING, plan=plan, current_observation={"ok": True}))
    assert route == "end"


def test_should_continue_routes_without_observation_to_observer() -> None:
    plan = Plan(
        plan_id="p-2",
        goal="x",
        steps=[Step(step_id="s-1", action="a", capability="noop", parameters={})],
    )
    route = should_continue(_state(task_status=TaskStatus.EXECUTING, plan=plan, current_observation=None))
    assert route == "observer"


def test_after_reasoner_defaults_to_executor_on_active_plan() -> None:
    plan = Plan(
        plan_id="p-3",
        goal="x",
        steps=[Step(step_id="s-1", action="a", capability="noop", parameters={})],
    )
    route = after_reasoner(_state(task_status=TaskStatus.EXECUTING, plan=plan))
    assert route == "executor"


def test_after_reasoner_routes_terminal_states_to_end() -> None:
    for status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
        route = after_reasoner(_state(task_status=status))
        assert route == "end"
