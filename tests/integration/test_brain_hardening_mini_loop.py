from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

import aria.core.brain.nodes.executor as executor_module
import aria.core.brain.nodes.observer as observer_module
import aria.core.brain.nodes.planner as planner_module
import aria.core.brain.nodes.reasoner as reasoner_module
from aria.adapters.redis.state_store import StateStore
from aria.core.brain.graph import Brain
from aria.core.brain.state import TaskStatus
from aria.core.eye import Observation
from aria.core.llm.base import LLMResponse, ModelRole
from aria.core.llm.router import Language, ModelTier, TaskType


class _FakeLLM:
    async def generate(self, messages, role=ModelRole.BRAIN, **kwargs):  # noqa: ANN001
        _ = role, kwargs
        system = str(messages[0].content if messages else "").lower()
        if "planning component" in system:
            return LLMResponse(
                content=(
                    '{"steps":['
                    '{"step_id":"step_1","action":"Open target","capability":"web.navigate","parameters":{"url":"https://example.com"}},'
                    '{"step_id":"step_2","action":"Extract text","capability":"web.extract","parameters":{}}'
                    ']}'
                ),
                model="fake",
                tokens_used=12,
                finish_reason="stop",
            )
        if "decision node" in system:
            return LLMResponse(
                content=(
                    '{"decision":"execute_next","rationale_short":["Proceed with validated next step"],'
                    '"risk_flags":[],"confidence":0.9,'
                    '"expected_state_change":"Step should finish","needs_observation":true}'
                ),
                model="fake",
                tokens_used=8,
                finish_reason="stop",
            )
        return LLMResponse(
            content='{"task_class":"web","reason":"fallback"}',
            model="fake",
            tokens_used=4,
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


class _FakeMemoryManager:
    def __init__(self, session_id: str, user_id: str, **kwargs) -> None:
        _ = session_id, user_id, kwargs

    async def build_context(self, goal: str, domain: str, max_tokens: int = 4000):
        _ = goal, domain, max_tokens
        return {"episodic": [], "skills": [], "policies": [], "knowledge": []}


class _FakeExecutionError:
    def __init__(self, message: str) -> None:
        self.message = message


class _FakeExecutionResult:
    def __init__(self, *, success: bool, result: dict | None = None, error: str | None = None) -> None:
        self.success = success
        self.result = result or {}
        self.error = _FakeExecutionError(error) if error else None


class _FakeHandExecutor:
    async def execute(self, call):  # noqa: ANN001
        capability = str(call.capability)
        if capability == "web.navigate":
            return _FakeExecutionResult(success=True, result={"url": "https://example.com", "title": "Example"})
        if capability == "web.extract":
            return _FakeExecutionResult(success=True, result={"text": "Example Domain"})
        return _FakeExecutionResult(success=True, result={"ok": True})


class _FakeEye:
    class _ScreenshotService:
        has_browser_page = True

    def __init__(self) -> None:
        self.screenshot_service = self._ScreenshotService()

    async def observe(self, domain: str, context: dict, source: str = "browser"):
        _ = domain, context, source
        return Observation(
            observation_id=str(uuid4()),
            source="browser",
            screenshot_ref="shot-1",
            page_url="https://example.com",
            page_title="Example",
            page_type="content",
            text_content="Example Domain",
        )


@pytest.mark.asyncio
async def test_brain_mini_loop_with_schema_and_structured_reasoning(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_llm = _FakeLLM()
    fake_router = _FakeRouter()

    monkeypatch.setattr(planner_module, "get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(planner_module, "get_llm_router", lambda: fake_router)
    monkeypatch.setattr(reasoner_module, "get_llm_router", lambda: fake_router)
    monkeypatch.setattr(planner_module, "MemoryManager", _FakeMemoryManager)

    async def _infra_ok() -> dict[str, object]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    async def _noop_emit(*_args, **_kwargs) -> str:  # noqa: ANN002, ANN003
        return "evt-test"

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)
    monkeypatch.setattr(observer_module, "get_eye", lambda: _FakeEye())
    monkeypatch.setattr(executor_module, "get_hand_executor", lambda: _FakeHandExecutor())
    monkeypatch.setattr(executor_module, "get_hand", lambda: None)

    brain = Brain()
    final_state = await brain.run(
        goal="Open example.com and extract the visible text.",
        domain="job_apply",
        session_id="sess-brain-mini-hardening",
        user_id="user-mini-hardening",
    )

    assert final_state["task_status"] == TaskStatus.COMPLETED
