from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_build_execution_result_from_capability_result_preserves_state_diff_defaults() -> None:
    call = CapabilityCall(
        capability="cli.run",
        parameters={"command": "echo ok"},
        context=ExecutionContext(trace_id="trace-46", step_id="step-46", session_id="sess-46"),
    )
    cap_result = CapabilityResult.ok({"stdout": "ok", "exit_code": 0})

    execution_result = build_execution_result_from_capability_result(call=call, capability_result=cap_result)

    assert execution_result.pre_action_state is None
    assert execution_result.post_action_state is None
    assert execution_result.state_diff_report is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["pre_action_state"] is None
    assert dumped["post_action_state"] is None
    assert dumped["state_diff_report"] is None

