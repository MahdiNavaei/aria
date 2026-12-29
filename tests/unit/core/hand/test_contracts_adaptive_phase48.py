from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_build_execution_result_from_capability_result_preserves_adaptive_decision_defaults() -> None:
    call = CapabilityCall(
        capability="web.wait",
        parameters={"seconds": 1},
        context=ExecutionContext(trace_id="trace-48", step_id="step-48", session_id="sess-48"),
    )
    cap_result = CapabilityResult.ok({"ok": True})

    execution_result = build_execution_result_from_capability_result(call=call, capability_result=cap_result)

    assert execution_result.adaptive_decision_summary is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["adaptive_decision_summary"] is None
