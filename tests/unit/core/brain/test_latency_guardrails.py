from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.core.brain.coordination import LoopBudget, LoopGuard
from aria.core.brain.state import Plan, Step, TaskStatus, create_initial_state
from aria.core.llm.base import LLMResponse, Message, ModelRole
from aria.core.llm.response_cache import generate_with_scoped_cache


class _FakeCacheStore:
    def __init__(self) -> None:
        self._cache: dict[str, dict] = {}

    async def cache_get(self, key: str):  # noqa: ANN001
        return self._cache.get(key)

    async def cache_set(self, key: str, value: dict, ttl: int | None = None) -> None:  # noqa: ANN001
        _ = ttl
        self._cache[key] = dict(value)


class _FakeLLMClient:
    def __init__(self) -> None:
        self.calls = 0

    async def generate(self, messages, role=ModelRole.BRAIN, **kwargs):  # noqa: ANN001
        _ = messages, role, kwargs
        self.calls += 1
        return LLMResponse(
            content="cached-response",
            model="fake",
            tokens_used=12,
            finish_reason="stop",
        )


@pytest.mark.asyncio
async def test_response_cache_avoids_duplicate_llm_call(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _FakeCacheStore()
    client = _FakeLLMClient()

    async def _fake_store() -> _FakeCacheStore:
        return store

    monkeypatch.setattr("aria.core.llm.response_cache.get_state_store", _fake_store)

    messages = [Message(role="user", content="hello")]
    first = await generate_with_scoped_cache(
        client=client,
        tenant_id="t1",
        user_id="u1",
        messages=messages,
        role=ModelRole.BRAIN,
        max_tokens=64,
        temperature=0.0,
    )
    second = await generate_with_scoped_cache(
        client=client,
        tenant_id="t1",
        user_id="u1",
        messages=messages,
        role=ModelRole.BRAIN,
        max_tokens=64,
        temperature=0.0,
    )

    assert client.calls == 1
    assert first.content == second.content
    assert second.metadata.get("cache_hit") is True


@pytest.mark.asyncio
async def test_response_cache_is_scoped_by_tenant_and_user(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _FakeCacheStore()
    client = _FakeLLMClient()

    async def _fake_store() -> _FakeCacheStore:
        return store

    monkeypatch.setattr("aria.core.llm.response_cache.get_state_store", _fake_store)
    messages = [Message(role="user", content="same prompt")]

    await generate_with_scoped_cache(
        client=client,
        tenant_id="tenant-a",
        user_id="user-1",
        messages=messages,
        role=ModelRole.BRAIN,
    )
    await generate_with_scoped_cache(
        client=client,
        tenant_id="tenant-b",
        user_id="user-1",
        messages=messages,
        role=ModelRole.BRAIN,
    )

    assert client.calls == 2


def _executing_state() -> dict:
    state = create_initial_state(
        session_id="sess-lat",
        user_id="user-lat",
        goal="goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = Plan(
        plan_id="plan-lat",
        goal="goal",
        steps=[Step(step_id="s1", action="do", capability="web.navigate", parameters={"url": "https://a"})],
    )
    return state


def test_loop_guard_budget_exhausted_on_llm_calls() -> None:
    state = _executing_state()
    state["llm_call_count"] = 3
    guard = LoopGuard(LoopBudget(max_llm_calls=2))
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "budget_exhausted"


def test_loop_guard_early_stops_on_stable_state_repetition() -> None:
    state = _executing_state()
    guard = LoopGuard(LoopBudget(max_repeated_state_signature=2))

    assert guard.observe(state) is None
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "loop_detected"


def test_loop_guard_detects_repeated_tool_signature() -> None:
    state = _executing_state()
    state["execution_history"] = []
    guard = LoopGuard(
        LoopBudget(max_repeated_tool_signature=5, max_repeated_state_signature=99),
    )

    for _ in range(4):
        state["execution_history"].append(
            SimpleNamespace(capability="web.click", parameters={"selector": "#submit"}),
        )
        assert guard.observe(state) is None

    state["execution_history"].append(
        SimpleNamespace(capability="web.click", parameters={"selector": "#submit"}),
    )
    violation = guard.observe(state)
    assert violation is not None
    assert violation["code"] == "loop_detected"


def test_loop_guard_does_not_count_tool_repeats_without_new_execution_record() -> None:
    state = _executing_state()
    state["execution_history"] = [
        SimpleNamespace(capability="web.click", parameters={"selector": "#submit"}),
    ]
    guard = LoopGuard(
        LoopBudget(max_repeated_tool_signature=2, max_repeated_state_signature=99),
    )

    for _ in range(6):
        assert guard.observe(state) is None
