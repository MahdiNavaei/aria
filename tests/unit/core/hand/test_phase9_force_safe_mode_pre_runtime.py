from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


@pytest.mark.asyncio
@pytest.mark.parametrize("single_phase_override", [False, True])
async def test_force_safe_mode_blocks_before_hand_runtime(
    monkeypatch: pytest.MonkeyPatch, single_phase_override: bool,
) -> None:
    store = InMemoryStateStore()

    async def get_store() -> InMemoryStateStore:
        return store

    async def unavailable_runtime():
        pytest.fail("Hand runtime must not initialize before explicit safe-mode confirmation")

    monkeypatch.setattr("aria.core.hand.idempotency.redis_store.get_state_store", get_store)
    monkeypatch.setattr("aria.core.hand.executor.get_hand", unavailable_runtime)
    monkeypatch.setattr(
        HandExecutor, "_feature_flag_enabled",
        staticmethod(lambda name, **_: name == "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM"),
    )

    call = CapabilityCall(
        capability="desktop.window.maximize",
        parameters={"window_handle": 1001},
        context=ExecutionContext(
            trace_id="safe-mode-test", step_id="step-1", session_id="safe-mode-session",
            domain="generic",
            metadata={"automation_mode": True, "allow_single_phase_submit": single_phase_override},
        ),
    )
    result = await HandExecutor().execute(call)

    assert result.success is False
    assert result.status == "blocked"
    assert result.error is not None
    assert result.error.code == "PHASE9_FORCE_SAFE_MODE_CONFIRM"
    assert result.error.details["safety_decision"] == "require_human"
    assert result.error.details["hitl_request"]["request_id"]
    assert result.result["evidence_pack"]["screenshot_before_hash"] is None
