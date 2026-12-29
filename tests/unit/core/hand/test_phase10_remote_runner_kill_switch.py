from __future__ import annotations

from aria.config import get_settings
from aria.core.config import get_feature_flag_manager
from aria.core.hand.remote_runner import RemoteRunnerGateway
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_phase10_remote_runner_kill_switch_blocks_delegation() -> None:
    settings = get_settings().tooling_execution.remote_runner
    old_enabled = bool(settings.enabled)
    old_caps = list(settings.delegate_capabilities)

    manager = get_feature_flag_manager()
    manager.set_flag("PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER", enabled=True)
    try:
        settings.enabled = True
        settings.delegate_capabilities = ["web.navigate"]
        gateway = RemoteRunnerGateway()
        call = CapabilityCall(
            capability="web.navigate",
            parameters={"url": "https://example.com"},
            context=ExecutionContext(trace_id="t", step_id="s", session_id="sid", domain="job_apply"),
        )
        assert gateway.should_delegate(call) is False
    finally:
        manager.set_flag("PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER", enabled=False)
        settings.enabled = old_enabled
        settings.delegate_capabilities = old_caps
