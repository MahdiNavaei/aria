from __future__ import annotations

import pytest

from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.planning.web_extraction import template_capabilities
from aria.core.brain.state import TaskStatus, create_initial_state


@pytest.mark.asyncio
async def test_planner_uses_web_extraction_template_for_persian_goal() -> None:
    goal = (
        "لطفا برو توی سایت example.com و هرچی فروشنده برای یک محصول هست رو "
        "اسم و قیمت و تخفیف رو بگیر و در فایل اکسل ذخیره کن توی دسکتاپ"
    )
    state = create_initial_state(
        session_id="test_session",
        user_id="default",
        goal=goal,
        domain="job_apply",
        user_preferences={"auto_approve": True},
        automation_mode=True,
    )
    node = PlannerNode()
    updates = await node(state)
    plan = updates.get("plan")
    assert plan is not None
    assert [step.capability for step in plan.steps] == template_capabilities()
    assert updates.get("task_status") == TaskStatus.EXECUTING
    todo = updates.get("todo_list") or []
    assert len(todo) == len(plan.steps)

