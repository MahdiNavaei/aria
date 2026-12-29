from __future__ import annotations

import pytest

from aria.core.brain.capability_specs import get_capability_spec_registry
from aria.core.brain.executor_core import ExecutorCore
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import Plan, Step, create_initial_state


def _planner_stub() -> PlannerNode:
    planner = object.__new__(PlannerNode)
    planner._executor_core = ExecutorCore()  # noqa: SLF001
    planner._capability_registry = get_capability_spec_registry()  # noqa: SLF001
    planner._known_capabilities = set(planner._capability_registry.all_specs().keys())  # noqa: SLF001
    planner._last_parse_used_fallback = False  # noqa: SLF001
    return planner


def test_plan_validation_rejects_unknown_capability() -> None:
    planner = _planner_stub()
    state = create_initial_state("sess-plan-1", "user-1", "Open site", "job_apply")
    plan = Plan(
        plan_id="p1",
        goal=state["goal"],
        steps=[
            Step(
                step_id="s1",
                action="Do unknown action",
                capability="web.unknown_capability",
                parameters={},
            ),
        ],
    )

    ok = planner._validate_plan_contract(plan, state)  # noqa: SLF001

    assert ok is False
    assert planner._last_parse_used_fallback is True  # noqa: SLF001


def test_plan_validation_rejects_invalid_params() -> None:
    planner = _planner_stub()
    state = create_initial_state("sess-plan-2", "user-2", "Navigate", "job_apply")
    plan = Plan(
        plan_id="p2",
        goal=state["goal"],
        steps=[
            Step(
                step_id="s1",
                action="Navigate to target",
                capability="web.navigate",
                parameters={},
            ),
        ],
    )

    ok = planner._validate_plan_contract(plan, state)  # noqa: SLF001

    assert ok is False
    assert planner._last_parse_used_fallback is True  # noqa: SLF001


def test_side_effect_steps_default_to_require_human_when_policy_enforced() -> None:
    planner = _planner_stub()
    state = create_initial_state("sess-plan-3", "user-3", "Submit form", "job_apply")
    state["user_preferences"] = {"require_human_for_side_effects": True}
    plan = Plan(
        plan_id="p3",
        goal=state["goal"],
        steps=[
            Step(
                step_id="s1",
                action="Click submit",
                capability="web.click",
                parameters={"text": "Submit"},
            ),
        ],
    )

    ok = planner._validate_plan_contract(plan, state)  # noqa: SLF001

    assert ok is True
    assert plan.steps[0].requires_human is True
    assert plan.steps[0].execution_config is not None


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "http://localhost:8000/admin",
        "http://169.254.169.254/latest/meta-data/",
    ],
)
def test_navigation_validation_blocks_local_and_metadata_destinations(url: str) -> None:
    planner = _planner_stub()
    state = create_initial_state("sess-plan-4", "user-4", "Navigate safely", "job_apply")
    plan = Plan(
        plan_id="p4",
        goal=state["goal"],
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": url},
            ),
        ],
    )

    ok = planner._validate_plan_contract(plan, state)  # noqa: SLF001

    assert ok is False
