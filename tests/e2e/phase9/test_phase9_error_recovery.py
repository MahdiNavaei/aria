from __future__ import annotations

import pytest

from aria.core.config import get_feature_flag_manager
from aria.core.hand.executor import HandExecutor
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase9_error_recovery_tool_block_has_actionable_reason(skip_if_not_e2e) -> None:  # noqa: ARG001
    manager = get_feature_flag_manager()
    manager.set_flag("PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION", enabled=True, rollout_percent=100)
    try:
        executor = HandExecutor()
        call = CapabilityCall(
            capability="web.extract",
            parameters={"selector": "body"},
            context=ExecutionContext(
                trace_id="phase9-e2e-error",
                step_id="step-1",
                session_id="session-1",
                metadata={"automation_mode": True},
            ),
        )
        result = await executor.execute(call)
        assert result.success is False
        assert result.error is not None
        assert result.error.code == "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION"
        assert "kill switch" in result.error.message.lower()
    finally:
        manager.set_flag("PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION", enabled=False, rollout_percent=100)
