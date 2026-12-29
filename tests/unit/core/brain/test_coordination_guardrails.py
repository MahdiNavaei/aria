from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.brain.nodes.planner as planner_module
from aria.core.brain.coordination import (
    ActionProposal,
    DecisionPriority,
    FinalDecider,
    LoopBudget,
    LoopGuard,
)
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.llm.base import LLMResponse, ModelRole


class _InvalidPlanLLM:
    async def generate(self, messages, role=ModelRole.BRAIN, **kwargs):  # noqa: ANN001
        _ = messages, role, kwargs
        return LLMResponse(content="not valid json", model="fake", tokens_used=1, finish_reason="stop")


class _FakeMemoryManager:
    def __init__(self, session_id: str, user_id: str, **kwargs) -> None:  # noqa: ANN003
        _ = session_id, user_id, kwargs

    async def build_context(self, goal: str, domain: str, max_tokens: int = 4000):  # noqa: ANN001
        _ = goal, domain, max_tokens
        return {"working": {"recent": ""}, "episodic": [], "skills": [], "policies": [], "knowledge": []}


def test_final_decider_prefers_user_intent_over_speed_on_conflict() -> None:
    decider = FinalDecider(supported_capabilities={"web.navigate", "web.extract"})
    decision = decider.decide(
        [
            ActionProposal(
                source="planner",
                capability="web.navigate",
                parameters={"url": "https://example.com"},
                priority=DecisionPriority.USER_INTENT,
                confidence=0.9,
            ),
            ActionProposal(
                source="router",
                capability="web.extract",
                parameters={"text": "title"},
                priority=DecisionPriority.SPEED,
                confidence=0.6,
            ),
        ],
    )

    assert decision.allowed is True
    assert decision.capability == "web.navigate"
    assert decision.selected_source == "planner"
    assert decision.conflicts
    assert "Selected by deterministic policy" in decision.rationale
    assert decision.to_log_dict()["rationale"]


def test_loop_guard_detects_repeated_state_signature() -> None:
    budget = LoopBudget(max_repeated_state_signature=3)
    guard = LoopGuard(budget)
    state = create_initial_state(
        session_id="sess-loop",
        user_id="user-loop",
        goal="test goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="plan-loop",
        goal="loop",
        steps=[Step(step_id="s1", action="do", capability="web.navigate", parameters={"url": "https://a"})],
    )

    assert guard.observe(state) is None
    assert guard.observe(state) is None
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "loop_detected"


def test_loop_guard_state_signature_tracks_retry_progress() -> None:
    guard = LoopGuard(
        LoopBudget(max_repeated_state_signature=2, max_repeated_tool_signature=99),
    )
    state = create_initial_state(
        session_id="sess-loop-progress",
        user_id="user-loop",
        goal="test goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="plan-loop",
        goal="loop",
        steps=[Step(step_id="s1", action="do", capability="web.navigate", parameters={"url": "https://a"})],
    )

    assert guard.observe(state) is None

    state["retry_count"] = 1
    assert guard.observe(state) is None

    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "loop_detected"


def test_loop_guard_self_reflection_budget_exhausts_without_progress() -> None:
    guard = LoopGuard(
        LoopBudget(
            max_self_reflections=2,
            max_repeated_state_signature=99,
            max_repeated_tool_signature=99,
        ),
    )
    state = create_initial_state(
        session_id="sess-reflect-no-progress",
        user_id="user-loop",
        goal="test goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="plan-loop",
        goal="loop",
        steps=[Step(step_id="s1", action="do", capability="web.navigate", parameters={"url": "https://a"})],
    )

    state["reasoning_trace"] = "reflection-1"
    assert guard.observe(state) is None
    state["reasoning_trace"] = "reflection-2"
    assert guard.observe(state) is None
    state["reasoning_trace"] = "reflection-3"
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "budget_exhausted"
    assert violation["details"]["budget"] == "max_self_reflections"


def test_loop_guard_self_reflection_budget_resets_on_tool_progress() -> None:
    guard = LoopGuard(
        LoopBudget(
            max_self_reflections=2,
            max_repeated_state_signature=99,
            max_repeated_tool_signature=99,
        ),
    )
    state = create_initial_state(
        session_id="sess-reflect-progress",
        user_id="user-loop",
        goal="test goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="plan-loop",
        goal="loop",
        steps=[Step(step_id="s1", action="do", capability="web.navigate", parameters={"url": "https://a"})],
    )

    state["reasoning_trace"] = "reflection-1"
    assert guard.observe(state) is None
    state["reasoning_trace"] = "reflection-2"
    assert guard.observe(state) is None

    state["execution_history"].append(
        SimpleNamespace(capability="web.navigate", parameters={"url": "https://a"}),
    )
    state["reasoning_trace"] = "reflection-after-progress-1"
    assert guard.observe(state) is None
    state["reasoning_trace"] = "reflection-after-progress-2"
    assert guard.observe(state) is None
    state["reasoning_trace"] = "reflection-after-progress-3"
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "budget_exhausted"
    assert violation["details"]["budget"] == "max_self_reflections"


def test_loop_budget_default_tool_repeat_threshold() -> None:
    state = create_initial_state(
        session_id="sess-budget-defaults",
        user_id="user-budget",
        goal="test defaults",
        domain="job_apply",
    )
    budget = LoopBudget.from_state(state)
    assert budget.max_repeated_tool_signature == 8
    assert budget.max_repeated_state_signature == 8


@pytest.mark.asyncio
async def test_planner_invalid_output_fails_safely_without_plan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(planner_module, "get_llm_client", lambda: _InvalidPlanLLM())
    monkeypatch.setattr(planner_module, "MemoryManager", _FakeMemoryManager)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    planner = PlannerNode()
    state = create_initial_state(
        session_id="sess-planner-invalid",
        user_id="user-1",
        goal="do complex task",
        domain="job_apply",
    )
    state["automation_mode"] = False
    update = await planner(state)

    assert update["task_status"] == TaskStatus.WAITING_HUMAN
    assert update["hitl_request"].reason == "planner_low_confidence"
    assert update.get("plan") is None


@pytest.mark.asyncio
async def test_planner_invalid_output_fails_fast_in_automation_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _noop_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(planner_module, "get_llm_client", lambda: _InvalidPlanLLM())
    monkeypatch.setattr(planner_module, "MemoryManager", _FakeMemoryManager)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    planner = PlannerNode()
    state = create_initial_state(
        session_id="sess-planner-auto",
        user_id="user-1",
        goal="do complex task",
        domain="job_apply",
        automation_mode=True,
    )
    update = await planner(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert update["error_code"] == "planner_low_confidence"
