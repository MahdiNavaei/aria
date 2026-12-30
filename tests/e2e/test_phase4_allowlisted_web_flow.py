from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


class _WebHand:
    def __init__(self, current_url: str) -> None:
        self.calls = 0
        self._current_url = current_url

    async def execute(self, capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        self.calls += 1
        return CapabilityResult.ok({"status": "ok", "current_url": self._current_url})

    async def get_web_current_url(self) -> str:
        return self._current_url


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase4_allowlisted_web_flow(skip_if_not_e2e, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ARG001
    store = InMemoryStateStore()
    hand = _WebHand("https://www.linkedin.com/jobs")

    async def _fake_store() -> InMemoryStateStore:
        return store

    async def _fake_get_hand() -> _WebHand:
        return hand

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", _fake_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", _fake_get_hand)

    executor = HandExecutor()
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://www.linkedin.com/jobs"},
        context=ExecutionContext(
            trace_id="trace-e2e-allow",
            step_id="step-e2e-allow",
            session_id="sess-e2e-allow",
            metadata={
                "approved_domains": ["linkedin.com"],
                "domain_scope_source": "user_goal",
                "automation_mode": True,
            },
        ),
    )

    result = await executor.execute(call)

    assert result.success is True
    assert hand.calls == 1

