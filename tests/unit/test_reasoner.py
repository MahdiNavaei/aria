from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import aria.core.brain.nodes.reasoner as reasoner_module
from aria.core.brain.nodes.reasoner import REASONER_SYSTEM_PROMPT, ReasonerNode
from aria.core.brain.state import (
    ExecutionRecord,
    Plan,
    Step,
    TaskStatus,
    create_initial_state,
)
from aria.core.llm.base import LLMResponse, ModelRole
from aria.core.llm.router import Language, ModelTier, TaskType


class _FakeLLM:
    async def generate(self, *args, **kwargs):  # noqa: ANN002, ANN003
        _ = args, kwargs
        return LLMResponse(
            content='{"reasoning":"ok","decision":"execute_next","confidence":0.8,"context_for_executor":{}}',
            model="fake",
            tokens_used=1,
            finish_reason="stop",
        )


class _FakeLLMReplan:
    async def generate(self, *args, **kwargs):  # noqa: ANN002, ANN003
        _ = args, kwargs
        return LLMResponse(
            content='{"reasoning":"unstable","decision":"replan","confidence":0.4,"context_for_executor":{}}',
            model="fake",
            tokens_used=1,
            finish_reason="stop",
        )


class _FakeLLMLongReasoning:
    async def generate(self, *args, **kwargs):  # noqa: ANN002, ANN003
        _ = args, kwargs
        long_reasoning = "SECRET_COT_LINE " * 120
        return LLMResponse(
            content=(
                "{"
                '"decision":"execute_next",'
                f'"reasoning":"{long_reasoning}",'
                f'"rationale_short":["{long_reasoning}"],'
                '"risk_flags":[],"confidence":0.9,'
                '"expected_state_change":"continue",'
                '"needs_observation":true'
                "}"
            ),
            model="fake",
            tokens_used=1,
            finish_reason="stop",
        )


class _FakeLLMRequestHuman:
    async def generate(self, *args, **kwargs):  # noqa: ANN002, ANN003
        _ = args, kwargs
        return LLMResponse(
            content=(
                "{"
                '"decision":"request_human",'
                '"rationale_short":["Need confirmation"],'
                '"risk_flags":[],"confidence":0.2,'
                '"expected_state_change":"Await user confirmation",'
                '"needs_observation":true'
                "}"
            ),
            model="fake",
            tokens_used=1,
            finish_reason="stop",
        )


class _FakeRouter:
    async def route(self, *args, **kwargs):  # noqa: ANN002, ANN003
        _ = args, kwargs
        return SimpleNamespace(
            selected_role=ModelRole.BRAIN,
            selected_model="fake",
            selected_tier=ModelTier.MEDIUM,
            task_type=TaskType.GENERAL,
            language=Language.EN,
            estimated_latency_ms=10,
            fallback_models=[],
        )

    def observe_outcome(self, **kwargs):  # noqa: ANN003
        _ = kwargs
        return None


def test_reasoner_prompt_explicitly_forbids_chain_of_thought() -> None:
    prompt = REASONER_SYSTEM_PROMPT.lower()
    assert "no chain-of-thought" in prompt
    assert "never expose internal hidden reasoning" in prompt


@pytest.mark.asyncio
async def test_reasoner_skips_llm_for_internal_brain_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        reasoner_module,
        "get_llm_client",
        lambda: (_ for _ in ()).throw(AssertionError("Reasoner should not call LLM for brain.* steps")),
    )
    monkeypatch.setattr(
        reasoner_module,
        "get_llm_router",
        lambda: (_ for _ in ()).throw(AssertionError("Reasoner should not call router for brain.* steps")),
    )

    node = ReasonerNode()
    state = create_initial_state("sess-brain-step", "user-brain-step", "Verify learning", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p-brain-step",
        goal="Verify learning",
        steps=[
            Step(
                step_id="s1",
                action="Verify pipeline",
                capability="brain.verify_learning_pipeline",
                parameters={},
            ),
        ],
    )
    state["current_observation"] = {"state": "ready", "source": "browser", "text_content": "status ok"}

    updates = await node(state)

    assert "Deterministic execute_next for internal brain capability" in str(updates.get("reasoning_trace") or "")
    assert updates.get("reasoner_no_progress_replan_count") == 0
    assert updates.get("reasoner_recovery_attempt") == 0
    reasoner_context = (updates.get("memory_context") or {}).get("reasoner_context") or {}
    assert reasoner_context.get("needs_observation") is False
    assert reasoner_context.get("confidence") == 1.0


@pytest.mark.asyncio
async def test_reasoner_replans_after_repeated_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLM())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-1", "user-1", "Do task", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p1",
        goal="Do task",
        steps=[
            Step(
                step_id="s1",
                action="Click button",
                capability="web.click",
                parameters={"text": "Submit"},
                retries=2,
            ),
        ],
    )
    state["current_observation"] = {"elements": [], "blockers": []}
    state["execution_history"] = [
        ExecutionRecord(
            step_id="x1",
            capability="web.click",
            parameters={},
            started_at=datetime.now(UTC),
            success=False,
        ),
        ExecutionRecord(
            step_id="x2",
            capability="web.click",
            parameters={},
            started_at=datetime.now(UTC),
            success=False,
        ),
    ]

    updates = await node(state)
    assert updates["plan"] is None


@pytest.mark.asyncio
async def test_reasoner_requests_human_on_captcha(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLM())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-2", "user-2", "Do task", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p2",
        goal="Do task",
        steps=[
            Step(
                step_id="s1",
                action="Click button",
                capability="web.click",
                parameters={"text": "Submit"},
            ),
        ],
    )
    state["current_observation"] = {
        "has_captcha": True,
        "blockers": [{"type": "captcha", "description": "challenge"}],
    }

    updates = await node(state)
    assert updates["task_status"] == TaskStatus.WAITING_HUMAN
    assert updates["hitl_request"].reason == "reasoner_uncertainty"


@pytest.mark.asyncio
async def test_reasoner_forces_execute_next_on_bootstrap_replan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-3", "user-3", "Go to digikala", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p3",
        goal="Go to digikala",
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://digikala.com"},
            ),
        ],
    )
    state["current_observation"] = {
        "source": "observer_fallback",
        "state": "error",
        "error": "vision_unavailable",
        "elements": [],
        "blockers": [],
        "text_content": "",
    }

    updates = await node(state)
    assert "plan" not in updates
    assert "Forced execute_next on bootstrap" in str(updates.get("reasoning_trace") or "")


@pytest.mark.asyncio
async def test_reasoner_forces_execute_next_on_low_context_second_web_step(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-4", "user-4", "Search product", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p4",
        goal="Search product",
        current_step_index=1,
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://digikala.com"},
            ),
            Step(
                step_id="s2",
                action="Search product",
                capability="web.agent",
                parameters={"instruction": "search exact product"},
            ),
        ],
    )
    state["current_observation"] = {
        "source": "browser",
        "state": "ready",
        "page_type": "unknown",
        "elements": [],
        "blockers": [],
        "text_content": "x" * 120,
    }
    state["execution_history"] = [
        ExecutionRecord(
            step_id="s1",
            capability="web.navigate",
            parameters={"url": "https://digikala.com"},
            started_at=datetime.now(UTC),
            success=True,
            result={"url": "https://www.digikala.com/"},
        ),
    ]
    state["current_attempt_execution_start"] = 0

    updates = await node(state)
    assert "plan" not in updates
    assert "Forced execute_next on bootstrap" in str(updates.get("reasoning_trace") or "")


@pytest.mark.asyncio
async def test_reasoner_forces_execute_next_on_new_attempt_first_step_with_prior_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-5", "user-5", "Go to digikala", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p5",
        goal="Go to digikala",
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://digikala.com"},
            ),
        ],
    )
    state["execution_history"] = [
        ExecutionRecord(
            step_id="old-step-1",
            capability="web.navigate",
            parameters={"url": "https://digikala.com"},
            started_at=datetime.now(UTC),
            success=True,
            result={"url": "https://www.digikala.com/"},
        ),
    ]
    # New plan attempt starts after existing history entries.
    state["current_attempt_execution_start"] = len(state["execution_history"])
    state["current_observation"] = {
        "source": "browser",
        "state": "ready",
        "page_type": "unknown",
        "elements": [],
        "blockers": [],
        "text_content": "x" * 120,
    }

    updates = await node(state)
    assert "plan" not in updates
    assert "Forced execute_next on bootstrap" in str(updates.get("reasoning_trace") or "")


@pytest.mark.asyncio
async def test_reasoner_drops_long_model_reasoning_from_persisted_trace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMLongReasoning())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-6", "user-6", "Continue task", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p6",
        goal="Continue task",
        steps=[
            Step(
                step_id="s1",
                action="Click continue",
                capability="web.click",
                parameters={"text": "Continue"},
            ),
        ],
    )
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    updates = await node(state)

    trace = str(updates.get("reasoning_trace") or "")
    assert "SECRET_COT_LINE" not in trace
    assert len(trace) <= 600
    reasoner_context = (updates.get("memory_context") or {}).get("reasoner_context") or {}
    rationale_short = reasoner_context.get("rationale_short") or []
    assert isinstance(rationale_short, list)
    assert 1 <= len(rationale_short) <= 3
    assert all(len(str(item)) <= 160 for item in rationale_short)


@pytest.mark.asyncio
async def test_reasoner_consumes_prior_reasoner_uncertainty_approval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMRequestHuman())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-7", "user-7", "Navigate and continue", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="p7",
        goal="Navigate and continue",
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://example.com"},
            ),
        ],
    )
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    state["hitl_response"] = {
        "action": "approve",
        "_hitl_reason": "reasoner_uncertainty",
        "_hitl_step_id": "s1",
        "_hitl_capability": "web.navigate",
    }

    updates = await node(state)

    assert "hitl_request" not in updates
    assert updates.get("hitl_response") is None
    assert "Human already approved this reasoner uncertainty" in str(updates.get("reasoning_trace") or "")


@pytest.mark.asyncio
async def test_reasoner_converts_replan_loop_into_deterministic_recovery_navigate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-loop-1", "user-loop-1", "Go to digikala", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    plan = Plan(
        plan_id="p-loop-1",
        goal="Go to digikala",
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://digikala.com"},
            ),
        ],
    )
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "current_url": "about:blank", "elements": []}
    fingerprint = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan,
        step_id="s1",
        capability="web.navigate",
        observation=state["current_observation"],
        state=state,
    )
    state["reasoner_no_progress_fingerprint"] = fingerprint
    state["reasoner_no_progress_replan_count"] = 1

    updates = await node(state)

    assert updates.get("reasoner_recovery_attempt") == 1
    assert "canonical target-domain navigate" in str(updates.get("reasoning_trace") or "")
    assert plan.current_step is not None
    assert plan.current_step.capability == "web.navigate"
    assert plan.current_step.parameters.get("url") == "https://digikala.com/"


@pytest.mark.asyncio
async def test_reasoner_recovery_navigate_uses_goal_domain_when_step_url_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-loop-3", "user-loop-3", "Go to example.org and continue", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    plan = Plan(
        plan_id="p-loop-3",
        goal="Go to example.org and continue",
        steps=[
            Step(
                step_id="s1",
                action="Navigate",
                capability="web.navigate",
                parameters={},
            ),
        ],
    )
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "current_url": "about:blank", "elements": []}
    fingerprint = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan,
        step_id="s1",
        capability="web.navigate",
        observation=state["current_observation"],
        state=state,
    )
    state["reasoner_no_progress_fingerprint"] = fingerprint
    state["reasoner_no_progress_replan_count"] = 1

    updates = await node(state)

    assert updates.get("reasoner_recovery_attempt") == 1
    assert plan.current_step is not None
    assert plan.current_step.capability == "web.navigate"
    assert plan.current_step.parameters.get("url") == "https://example.org/"


@pytest.mark.asyncio
async def test_reasoner_recovery_keeps_web_agent_as_search_for_web_agent_steps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state(
        "sess-loop-agent-1",
        "user-loop-agent-1",
        "Open digikala.com and find exact product page",
        "job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    plan = Plan(
        plan_id="p-loop-agent-1",
        goal="Open digikala.com and find exact product page",
        steps=[
            Step(
                step_id="s2",
                action="Search product page",
                capability="web.agent",
                parameters={"instruction": "search product on site"},
            ),
        ],
    )
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "current_url": "https://www.digikala.com/", "elements": []}
    fingerprint = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan,
        step_id="s2",
        capability="web.agent",
        observation=state["current_observation"],
        state=state,
    )
    state["reasoner_no_progress_fingerprint"] = fingerprint
    state["reasoner_no_progress_replan_count"] = 1

    updates = await node(state)

    assert updates.get("reasoner_recovery_attempt") == 1
    assert "web.agent" in str(updates.get("reasoning_trace") or "")
    assert plan.current_step is not None
    assert plan.current_step.capability == "web.agent"
    assert str(plan.current_step.parameters.get("instruction") or "").strip()
    assert str(plan.current_step.parameters.get("query") or "").strip()


def test_reasoner_no_progress_fingerprint_ignores_plan_id() -> None:
    node = ReasonerNode()
    state = create_initial_state("sess-fp", "user-fp", "Go to digikala", "job_apply")
    observation = {"state": "ready", "current_url": "about:blank", "elements": []}
    plan_a = Plan(
        plan_id="p-loop-a",
        goal="Go to digikala",
        steps=[Step(step_id="s1", action="Navigate", capability="web.navigate", parameters={})],
    )
    plan_b = Plan(
        plan_id="p-loop-b",
        goal="Go to digikala",
        steps=[Step(step_id="s1", action="Navigate", capability="web.navigate", parameters={})],
    )

    fingerprint_a = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan_a,
        step_id="s1",
        capability="web.navigate",
        observation=observation,
        state=state,
    )
    fingerprint_b = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan_b,
        step_id="s1",
        capability="web.navigate",
        observation=observation,
        state=state,
    )

    assert fingerprint_a == fingerprint_b


@pytest.mark.asyncio
async def test_reasoner_stops_after_recovery_budget_exhausted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: _FakeLLMReplan())
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: _FakeRouter())

    node = ReasonerNode()
    state = create_initial_state("sess-loop-2", "user-loop-2", "Find product", "job_apply")
    state["task_status"] = TaskStatus.EXECUTING
    plan = Plan(
        plan_id="p-loop-2",
        goal="Find product",
        steps=[
            Step(
                step_id="s1",
                action="Search",
                capability="web.agent",
                parameters={"instruction": "search"},
            ),
        ],
    )
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "current_url": "about:blank", "elements": []}
    fingerprint = node._build_no_progress_fingerprint(  # noqa: SLF001
        plan=plan,
        step_id="s1",
        capability="web.agent",
        observation=state["current_observation"],
        state=state,
    )
    state["reasoner_no_progress_fingerprint"] = fingerprint
    state["reasoner_no_progress_replan_count"] = 1
    state["reasoner_recovery_attempt"] = 2

    updates = await node(state)

    assert updates.get("task_status") == TaskStatus.FAILED
    assert updates.get("error_code") == "no_progress_replan_loop"
    assert "no_progress_replan_loop" in (updates.get("error_details") or {}).get("risk_flags", [])
