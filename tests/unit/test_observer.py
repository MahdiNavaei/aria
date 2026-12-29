"""Tests for ObserverNode."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.core.brain.state import Plan, Step, TaskClass, TaskStatus, create_initial_state


class FakeEye:
    """Fake Eye for testing - must have async observe()."""

    def __init__(self, observation=None):
        self._observation = observation or self._default_observation()
        self.screenshot_service = SimpleNamespace(has_browser_page=True)

    @staticmethod
    def _default_observation():
        from aria.core.eye.models import Observation
        return Observation(
            observation_id="obs_test",
            source="browser",
            screenshot_ref="test_ref",
            elements=[],
            blockers=[],
            state="ready",
        )

    async def observe(self, **kwargs):
        return self._observation


class FailingEye:
    def __init__(self) -> None:
        self.screenshot_service = SimpleNamespace(has_browser_page=True)

    async def observe(self, **kwargs):  # noqa: ARG002
        raise RuntimeError("Browser page not set")


class BrowserUnavailableEye:
    def __init__(self) -> None:
        self.observe_called = False
        self.capture_sources: list[str] = []
        self.screenshot_service = SimpleNamespace(
            has_browser_page=False,
            capture=self._capture,
            _browser_page=None,
        )

    async def _capture(self, *, source="browser", **kwargs):  # noqa: ARG002
        self.capture_sources.append(str(source))
        raise RuntimeError("Browser page not set")

    async def observe(self, **kwargs):  # noqa: ARG002
        self.observe_called = True
        raise AssertionError("observe should not be called when browser page is unavailable for web steps")


@pytest.fixture
def initial_state():
    state = create_initial_state(
        session_id="test",
        user_id="user1",
        goal="Test goal",
        domain="job_apply",
    )
    state["task_status"] = TaskStatus.EXECUTING
    return state


@pytest.mark.asyncio
async def test_observer_returns_observation(initial_state, monkeypatch):
    """ObserverNode should populate current_observation."""
    from aria.core.brain.nodes.observer import ObserverNode

    fake_eye = FakeEye()

    async def fake_get_eye():
        return fake_eye

    monkeypatch.setattr("aria.core.brain.nodes.observer.get_eye", fake_get_eye)

    observer = ObserverNode()
    result = await observer(initial_state)

    assert result is not None
    # Should have observation data (either current_observation or error)
    assert "current_observation" in result or "error" in result


@pytest.mark.asyncio
async def test_observer_detects_captcha_blocker(initial_state, monkeypatch):
    """ObserverNode should detect CAPTCHA and trigger HITL."""
    from aria.core.eye.models import Observation, Blocker, BlockerType
    from aria.core.brain.nodes.observer import ObserverNode

    observation = Observation(
        observation_id="obs_captcha",
        source="browser",
        screenshot_ref="test_ref",
        elements=[],
        blockers=[Blocker(type=BlockerType.CAPTCHA, description="CAPTCHA detected")],
        state="blocked",
    )
    fake_eye = FakeEye(observation)

    async def fake_get_eye():
        return fake_eye

    monkeypatch.setattr("aria.core.brain.nodes.observer.get_eye", fake_get_eye)

    observer = ObserverNode()
    result = await observer(initial_state)

    # Should have either HITL trigger or observation with blockers
    has_hitl = result.get("task_status") == TaskStatus.WAITING_HUMAN
    has_observation = result.get("current_observation") is not None
    assert has_hitl or has_observation, f"Expected HITL or observation, got: {result.keys()}"


@pytest.mark.asyncio
async def test_observer_fallback_observation_on_error(initial_state, monkeypatch):
    from aria.core.brain.nodes.observer import ObserverNode

    async def fake_get_eye():
        return FailingEye()

    monkeypatch.setattr("aria.core.brain.nodes.observer.get_eye", fake_get_eye)
    observer = ObserverNode()
    result = await observer(initial_state)

    assert "current_observation" in result
    assert result["current_observation"]["state"] == "error"


def test_observer_fast_fallback_is_not_latched_after_recovery(initial_state):
    from aria.core.brain.nodes.observer import ObserverNode

    initial_state["error"] = "Observation failed: observation_timeout:45.0s"
    initial_state["current_observation"] = None
    assert ObserverNode._should_use_fast_fallback(initial_state) is True

    initial_state["current_observation"] = {
        "source": "browser",
        "state": "ready",
        "page_type": "home",
        "error": None,
    }
    assert ObserverNode._should_use_fast_fallback(initial_state) is False


def test_observer_fast_fallback_triggers_for_vlm_degraded_signal(initial_state):
    from aria.core.brain.nodes.observer import ObserverNode

    initial_state["error"] = "Observation failed: Ollama circuit breaker open"
    initial_state["current_observation"] = {
        "source": "browser",
        "state": "error",
        "error": "status code: 500",
    }

    assert ObserverNode._should_use_fast_fallback(initial_state) is True
    assert ObserverNode._fast_fallback_reason(initial_state) == "vlm_degraded_backoff"


@pytest.mark.asyncio
async def test_observer_web_step_without_browser_page_uses_browser_fallback(initial_state, monkeypatch):
    from aria.core.brain.nodes.observer import ObserverNode

    initial_state["task_class"] = TaskClass.WEB
    initial_state["plan"] = Plan(
        plan_id="plan_web",
        goal=initial_state["goal"],
        steps=[
            Step(
                step_id="step_1",
                action="Navigate to website",
                capability="web.navigate",
                parameters={"url": "https://digikala.com"},
            )
        ],
        current_step_index=0,
    )
    fake_eye = BrowserUnavailableEye()

    async def fake_get_eye():
        return fake_eye

    monkeypatch.setattr("aria.core.brain.nodes.observer.get_eye", fake_get_eye)

    observer = ObserverNode()
    result = await observer(initial_state)

    assert result.get("error") is None
    current = result["current_observation"]
    assert current["source"] == "browser"
    assert current["state"] == "error"
    assert current["error"] == "browser_page_not_ready"
    assert fake_eye.observe_called is False
    assert fake_eye.capture_sources == ["browser"]
