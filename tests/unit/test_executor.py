import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state


class _DummyError:
    def __init__(self, message: str) -> None:
        self.message = message


class _DummyExecutionResult:
    def __init__(self, *, success: bool, result: dict | None = None, error: str | None = None) -> None:
        self.success = success
        self.result = result or {}
        self.error = _DummyError(error) if error else None


class _DummyHandExecutor:
    def __init__(self, result: _DummyExecutionResult) -> None:
        self._result = result

    async def execute(self, call):  # noqa: ANN001
        _ = call
        return self._result


@pytest.mark.asyncio
async def test_executor_success(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*args, **kwargs):  # noqa: ANN001
        return True, None

    async def _no_policies(*args, **kwargs):  # noqa: ANN001
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)

    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(
        executor_module,
        "get_hand_executor",
        lambda: _DummyHandExecutor(_DummyExecutionResult(success=True, result={"ok": True})),
    )
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    plan = Plan(
        plan_id="plan-1",
        goal="goal",
        steps=[
            Step(
                step_id="step-1",
                action="do",
                capability="web.navigate",
                parameters={"url": "https://example.com"},
            ),
        ],
    )

    state = create_initial_state(
        session_id="sess-1",
        user_id="user-1",
        goal="goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}

    update = await node(state)

    assert update["task_status"] == TaskStatus.COMPLETED
    assert update["last_result"]["ok"] is True
    assert isinstance(update["last_result"], dict)


@pytest.mark.asyncio
async def test_executor_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _trust_ok(*args, **kwargs):  # noqa: ANN001
        return True, None

    async def _no_policies(*args, **kwargs):  # noqa: ANN001
        return None

    from aria.core.trust.integration import TrustGate  # noqa: PLC0415

    monkeypatch.setattr(TrustGate, "check_execution", _trust_ok)

    node = ExecutorNode()
    monkeypatch.setattr(node, "_evaluate_policies", _no_policies)
    monkeypatch.setattr(
        executor_module,
        "get_hand_executor",
        lambda: _DummyHandExecutor(_DummyExecutionResult(success=False, result={}, error="failed execution")),
    )
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    plan = Plan(
        plan_id="plan-2",
        goal="goal",
        steps=[
            Step(
                step_id="step-1",
                action="do",
                capability="web.navigate",
                parameters={"url": "https://example.com"},
                max_retries=1,
            ),
        ],
    )

    state = create_initial_state(
        session_id="sess-2",
        user_id="user-2",
        goal="goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = plan
    state["current_observation"] = {"state": "ready", "page_url": "https://example.com"}
    state["plan_attempts"] = 1
    state["max_plan_attempts"] = 1

    update = await node(state)

    assert update["task_status"] == TaskStatus.FAILED
    assert "failed execution" in update["error"]
