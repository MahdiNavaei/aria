from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_build_execution_result_from_capability_result_preserves_phase49_hierarchical_defaults() -> None:
    call = CapabilityCall(
        capability="web.wait",
        parameters={"seconds": 1},
        context=ExecutionContext(trace_id="trace-49", step_id="step-49", session_id="sess-49"),
    )
    cap_result = CapabilityResult.ok({"ok": True})

    execution_result = build_execution_result_from_capability_result(call=call, capability_result=cap_result)

    assert execution_result.hierarchical_planning_summary is None
    assert execution_result.simulation_divergence_summary is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["hierarchical_planning_summary"] is None
    assert dumped["simulation_divergence_summary"] is None

