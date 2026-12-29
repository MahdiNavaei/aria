from __future__ import annotations

from datetime import UTC, datetime

import pytest

from aria.core.brain.graph import should_continue
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.nodes.reasoner import ReasonerNode
from aria.core.brain.state import Plan, Step, StepStatus, TaskStatus, create_initial_state


def _make_plan() -> Plan:
    return Plan(
        plan_id="plan_1",
        goal="test",
        steps=[
            Step(
                step_id="step_1",
                action="Navigate",
                capability="web.navigate",
                parameters={"url": "https://example.com"},
                status=StepStatus.PENDING,
            )
        ],
    )


def test_graph_routes_to_observer_when_no_observation() -> None:
    state = create_initial_state(
        session_id="s1",
        user_id="u1",
        goal="go to example.com",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = _make_plan()
    state["current_observation"] = None
    assert should_continue(state) == "observer"


@pytest.mark.asyncio
async def test_reasoner_fails_without_observation() -> None:
    state = create_initial_state(
        session_id="s1",
        user_id="u1",
        goal="go to example.com",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = _make_plan()
    state["current_observation"] = None
    updates = await ReasonerNode()(state)
    assert updates.get("task_status") == TaskStatus.FAILED
    assert updates.get("error") == "observe_before_action_violation"


@pytest.mark.asyncio
async def test_executor_fails_without_observation_for_non_brain_capability() -> None:
    state = create_initial_state(
        session_id="s1",
        user_id="u1",
        goal="go to example.com",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = _make_plan()
    state["current_observation"] = None
    updates = await ExecutorNode()(state)
    assert updates.get("task_status") == TaskStatus.FAILED
    assert updates.get("error") == "observe_before_action_violation"


@pytest.mark.asyncio
async def test_executor_clears_observation_on_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    state = create_initial_state(
        session_id="s1",
        user_id="u1",
        goal="go to example.com",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = _make_plan()
    state["current_observation"] = {"url": "https://example.com"}
    state["retry_count"] = 0

    node = ExecutorNode()

    async def _no_policies(*args, **kwargs):  # noqa: ANN001, D401
        return None

    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)

    async def _trust_ok(*args, **kwargs):  # noqa: ANN001
        return True, None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)

    class _DummyErr:
        message = "failed"

    class _DummyExecutionResult:
        success = False
        result = {}
        error = _DummyErr()

    class _DummyHandExecutor:
        async def execute(self, call):  # noqa: ANN001
            return _DummyExecutionResult()

    from aria.core.brain.nodes import executor as executor_module  # noqa: PLC0415

    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _DummyHandExecutor())
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    updates = await node(state)
    assert updates.get("current_observation") is None
