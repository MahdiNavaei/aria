from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

import aria.core.hand.remote_runner as remote_runner_module
from aria.core.hand.capability import CapabilityResult
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def _settings(*, allowed: list[str]) -> SimpleNamespace:
    return SimpleNamespace(
        env="production",
        tooling_execution=SimpleNamespace(
            remote_runner=SimpleNamespace(
                enabled=True,
                endpoint="local://inproc",
                require_mtls=False,
                enforce_allowlist_in_production=True,
                disable_when_allowlist_missing=False,
                expected_runner_identity="local.inproc",
                mtls_client_cert_path="",
                mtls_client_key_path="",
                mtls_ca_cert_path="",
                allowed_runner_identities=list(allowed),
                delegate_capabilities=["cursor.run_command"],
            ),
        ),
    )


def _call() -> CapabilityCall:
    return CapabilityCall(
        capability="cursor.run_command",
        parameters={"command": "echo hello"},
        context=ExecutionContext(
            trace_id=f"trace-{uuid4().hex[:8]}",
            session_id=f"sess-{uuid4().hex[:8]}",
            step_id="phase6_1_remote_runner",
        ),
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase6_1_unauthorized_runner_is_blocked_before_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(remote_runner_module, "get_settings", lambda: _settings(allowed=["runner-a"]))
    monkeypatch.setattr(remote_runner_module, "_GATEWAY", None)
    gateway = remote_runner_module.get_remote_runner_gateway()

    calls = {"count": 0}

    async def _execute_fn(capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        calls["count"] += 1
        return CapabilityResult.ok({"status": "executed"})

    with pytest.raises(RuntimeError, match="preflight blocked"):
        await gateway.execute(call=_call(), execute_fn=_execute_fn)
    assert calls["count"] == 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase6_1_authorized_runner_executes_and_returns_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(remote_runner_module, "get_settings", lambda: _settings(allowed=["local.inproc"]))
    monkeypatch.setattr(remote_runner_module, "_GATEWAY", None)
    gateway = remote_runner_module.get_remote_runner_gateway()

    calls = {"count": 0}

    async def _execute_fn(capability: str, parameters: dict, context: dict) -> CapabilityResult:
        _ = capability, parameters, context
        calls["count"] += 1
        return CapabilityResult.ok({"status": "executed"})

    response = await gateway.execute(call=_call(), execute_fn=_execute_fn)
    assert calls["count"] == 1
    assert response.success is True
    assert response.runner_identity == "local.inproc"
    assert response.receipt_signature.startswith("receipt:")
