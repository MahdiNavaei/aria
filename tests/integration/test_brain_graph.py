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
from aria.core.hand import CapabilityResult
from aria.core.llm.base import LLMResponse, ModelRole


class FakeLLM:
    async def generate(self, messages, role=ModelRole.BRAIN, **kwargs):
        _ = messages
        _ = role
        _ = kwargs
        return LLMResponse(
            content=(
                '{"steps": ['
                '{"step_id": "step_1", "action": "Open", '
                '"capability": "web.navigate", '
                '"parameters": {"url": "https://www.linkedin.com/jobs/view/123"}}'
                ']}'
            ),
            model="fake",
            tokens_used=10,
            finish_reason="stop",
        )


class FakeMemoryManager:
    def __init__(self, session_id: str, user_id: str, **kwargs) -> None:
        _ = session_id
        _ = user_id
        _ = kwargs

    async def build_context(self, goal: str, domain: str, max_tokens: int = 4000):
        _ = goal
        _ = domain
        _ = max_tokens
        return {"episodic": [], "skills": [], "policies": []}


class FakeHand:
    async def execute(self, capability: str, parameters: dict, context: dict):
        _ = capability
        url = str(parameters.get("url") or "https://www.linkedin.com/jobs/view/123")
        _ = context
        return CapabilityResult(success=True, data={"ok": True, "url": url})


class FakeEye:
    class _ScreenshotService:
        has_browser_page = True

    def __init__(self) -> None:
        self.screenshot_service = self._ScreenshotService()

    async def observe(self, domain: str, context: dict, source: str = "browser"):
        _ = domain
        _ = context
        _ = source
        return Observation(
            observation_id=str(uuid4()),
            source="browser",
            screenshot_ref="fake_screenshot_ref",
        )


@pytest.mark.asyncio
async def test_brain_graph_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_llm = FakeLLM()
    monkeypatch.setattr(planner_module, "get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(reasoner_module, "get_llm_client", lambda: fake_llm)
    monkeypatch.setattr(planner_module, "MemoryManager", FakeMemoryManager)

    async def _infra_ok() -> dict[str, object]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        # Brain preflight only asserts Redis-backed store type at startup.
        return StateStore()

    async def _noop_emit(*_args, **_kwargs) -> str:  # noqa: ANN002, ANN003
        return "evt-test"

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _noop_emit)

    async def fake_get_hand():
        return FakeHand()

    async def fake_get_eye():
        return FakeEye()

    monkeypatch.setattr(executor_module, "get_hand", fake_get_hand)
    monkeypatch.setattr(observer_module, "get_eye", fake_get_eye)

    brain = Brain()
    final_state = await brain.run(
        goal="Apply to job",
        domain="job_apply",
        session_id="sess-graph",
        user_id="user-graph",
    )

    assert final_state["task_status"] == TaskStatus.COMPLETED
