from __future__ import annotations

from uuid import uuid4

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext


class _FakeHand:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"status": "ok"})


class _FakeTrustGate:
    @staticmethod
    async def check_execution(
        capability: str, parameters: dict, context: dict
    ) -> tuple[bool, str | None]:
        _ = capability, parameters, context
        return True, None


class _RecordingHand:
    def __init__(self) -> None:
        self.last_parameters: dict | None = None
        self.last_context: dict | None = None

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability
        self.last_parameters = dict(parameters)
        self.last_context = dict(context)
        return CapabilityResult.ok({"status": "ok"})


class _NoopWebHand:
    def __init__(self) -> None:
        self.called = 0

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.called += 1
        return CapabilityResult.ok({"status": "ok"})

    async def get_web_current_url(self) -> str:
        return "https://www.linkedin.com/jobs/view/100"


class _BlankBrowserUrlHand:
    def __init__(self, destination: str) -> None:
        self.called = 0
        self.destination = destination

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.called += 1
        return CapabilityResult.ok({"status": "ok", "url": self.destination})

    async def get_web_current_url(self) -> str:
        return "about:blank"


class _ExplodingTrustRegistry:
    @staticmethod
    def resolve(**_kwargs):
        raise AssertionError("local actions must not consult the tool trust registry")

    @staticmethod
    def record_execution(**_kwargs) -> None:
        raise AssertionError("local actions must not write trust history")


@pytest.mark.asyncio
async def test_hand_executor_idempotency(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_hand = _FakeHand()
    shared_store = InMemoryStateStore()

    async def _fake_get_hand() -> _FakeHand:
        return fake_hand

    async def _fake_store() -> InMemoryStateStore:
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(trace_id="t-1", step_id="s-1", session_id="sess-1"),
    )

    first = await executor.execute(call)
    second = await executor.execute(call)

    assert first.success is True
    assert second.success is True
    assert fake_hand.calls == 1


@pytest.mark.asyncio
async def test_hand_executor_trust_block(monkeypatch: pytest.MonkeyPatch) -> None:
    shared_store = InMemoryStateStore()

    class _BlockedTrustGate:
        @staticmethod
        async def check_execution(
            capability: str, parameters: dict, context: dict
        ) -> tuple[bool, str | None]:
            _ = capability, parameters, context
            return False, "blocked by policy"

    async def _fake_get_hand() -> _FakeHand:
        return _FakeHand()

    async def _fake_store() -> InMemoryStateStore:
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _BlockedTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(
            trace_id=f"t-{uuid4().hex[:8]}",
            step_id=f"s-{uuid4().hex[:8]}",
            session_id=f"sess-{uuid4().hex[:8]}",
        ),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert result.error is not None
    assert result.error.category.value == "trust_blocked"


def test_capability_call_idempotency_key_stable_for_same_payload() -> None:
    base = {
        "capability": "web.navigate",
        "parameters": {"url": "https://example.com"},
        "context": ExecutionContext(
            trace_id="trace-1", step_id="step-1", session_id="sess-1", attempt=2
        ),
    }
    call_1 = CapabilityCall(**base)
    call_2 = CapabilityCall(**base)
    key_1 = call_1.ensure_idempotency_key()
    key_2 = call_2.ensure_idempotency_key()

    changed = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.org"},
        context=ExecutionContext(
            trace_id="trace-1", step_id="step-1", session_id="sess-1", attempt=2
        ),
    )
    key_3 = changed.ensure_idempotency_key()

    assert key_1 == key_2
    assert key_3 != key_1


@pytest.mark.asyncio
async def test_executor_uses_execution_config_timeout_and_ignores_timeout_in_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    shared_store = InMemoryStateStore()
    recording_hand = _RecordingHand()

    async def _fake_get_hand() -> _RecordingHand:
        return recording_hand

    async def _fake_store():
        return shared_store

    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com", "timeout": 999999, "retry_count": 999},
        context=ExecutionContext(trace_id="trace-x", step_id="step-x", session_id="sess-x"),
        execution_config=ExecutionConfig(timeout_ms=1200, retry_count=0),
    )

    result = await executor.execute(call)

    assert result.success is True
    assert isinstance(recording_hand.last_parameters, dict)
    assert "timeout" not in recording_hand.last_parameters
    assert "retry_count" not in recording_hand.last_parameters
    assert isinstance(recording_hand.last_context, dict)
    assert recording_hand.last_context.get("timeout") == 1


@pytest.mark.asyncio
async def test_submit_like_action_requires_phase2_approval_even_in_safe_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    hand = _NoopWebHand()

    async def _fake_store():
        return store

    async def _fake_get_hand() -> _NoopWebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "View details", "role": "button"},
        context=ExecutionContext(
            trace_id="trace-two-phase",
            step_id="step-two-phase",
            session_id="sess-two-phase",
            metadata={
                "automation_mode": True,
                "approved_domains": ["linkedin.com"],
                "domain_scope_source": "user_goal",
                "goal_domain": "job_apply",
            },
        ),
        execution_config=ExecutionConfig(timeout_ms=2000),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert hand.called == 0
    assert result.error is not None
    assert result.error.category.value == "permission"
    assert isinstance(result.error.details, dict)
    assert result.error.details.get("error_code") == "two_phase_commit_required"


@pytest.mark.asyncio
async def test_injection_risk_blocks_side_effect_without_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    hand = _NoopWebHand()

    async def _fake_store():
        return store

    async def _fake_get_hand() -> _NoopWebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(
            trace_id="trace-injection",
            step_id="step-injection",
            session_id="sess-injection",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": ["linkedin.com"],
                "risk_flags": ["prompt_injection_suspected"],
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is False
    assert hand.called == 0
    assert result.error is not None
    assert result.error.category.value == "permission"
    assert isinstance(result.error.details, dict)
    assert result.error.details.get("error_code") == "HAND_SIDE_EFFECT_REQUIRES_HITL"


@pytest.mark.asyncio
async def test_local_actions_skip_trust_registry_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    hand = _NoopWebHand()

    async def _fake_store():
        return store

    async def _fake_get_hand() -> _NoopWebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001
    executor._trust_registry = _ExplodingTrustRegistry()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(
            trace_id="trace-local-trust",
            step_id="step-local-trust",
            session_id="sess-local-trust",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": ["linkedin.com"],
                "domain_scope_source": "user_goal",
                "automation_mode": True,
                "phase2_approved": True,
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is True
    assert hand.called == 1
    assert isinstance(result.result, dict)
    assert (
        result.result.get("trust_resolution", {}).get("reason_code")
        == "trust_scoring_skipped_local"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("destination", "allowed"), [("https://linkedin.com", True), ("https://digikala.com", False)]
)
async def test_runtime_url_prefers_network_destination_when_browser_is_blank(
    monkeypatch: pytest.MonkeyPatch,
    destination: str,
    allowed: bool,
) -> None:
    store = InMemoryStateStore()
    hand = _BlankBrowserUrlHand(destination)

    async def _fake_store():
        return store

    async def _fake_get_hand() -> _BlankBrowserUrlHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.reliability.effect_ledger.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    executor._trust_gate = _FakeTrustGate()  # noqa: SLF001

    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": destination},
        context=ExecutionContext(
            trace_id="trace-blank-url",
            step_id="step-blank-url",
            session_id="sess-blank-url",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": [destination.split("://")[1]],
                "domain_scope_source": "user_goal",
                "phase2_approved": True,
                "judge_approved": True,
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is allowed
    assert hand.called == 1
    assert isinstance(result.result, dict)
    assert result.result.get("current_url") == destination
    if not allowed:
        assert result.error is not None
        assert result.error.code == "EFFECT_OUTCOME_UNKNOWN"
        assert not result.error.recoverable
