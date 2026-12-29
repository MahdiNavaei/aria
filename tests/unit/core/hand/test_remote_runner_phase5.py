from __future__ import annotations

import pytest

from aria.config import settings as settings_module
from aria.core.hand.capability import CapabilityResult
from aria.core.hand.remote_runner import get_remote_runner_gateway
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


@pytest.mark.asyncio
async def test_phase5_remote_runner_delegates_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    original_get_settings = settings_module.get_settings

    def _fake_settings():
        settings = original_get_settings()
        settings.tooling_execution.remote_runner.enabled = True
        settings.tooling_execution.remote_runner.require_mtls = False
        settings.tooling_execution.remote_runner.allowed_runner_identities = ["local.inproc"]
        settings.tooling_execution.remote_runner.delegate_capabilities = ["cursor.run_command"]
        settings.tooling_execution.remote_runner.endpoint = "local://test"
        return settings

    monkeypatch.setattr("aria.core.hand.remote_runner.get_settings", _fake_settings)
    monkeypatch.setattr("aria.core.hand.remote_runner._GATEWAY", None)

    gateway = get_remote_runner_gateway()
    call = CapabilityCall(
        capability="cursor.run_command",
        parameters={"command": "echo hi"},
        context=ExecutionContext(trace_id="t", step_id="s", session_id="sess"),
    )

    assert gateway.should_delegate(call) is True

    async def _execute(capability: str, parameters: dict, context: dict) -> CapabilityResult:
        assert "routing_decision_id" not in context
        return CapabilityResult.ok({"ok": True, "capability": capability, "context": context})

    response = await gateway.execute(call=call, execute_fn=_execute)
    assert response.success is True
    assert isinstance(response.remote_run_id, str)
