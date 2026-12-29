from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_build_execution_result_from_capability_result_preserves_world_model_defaults() -> None:
    call = CapabilityCall(
        capability="web.extract",
        parameters={"instruction": "extract"},
        context=ExecutionContext(trace_id="trace-47", step_id="step-47", session_id="sess-47"),
    )
    cap_result = CapabilityResult.ok({"offers": [{"seller": "A"}]})

    execution_result = build_execution_result_from_capability_result(call=call, capability_result=cap_result)

    assert execution_result.predicted_trajectory_scores == []
    assert execution_result.world_model_delta_summary is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["predicted_trajectory_scores"] == []
    assert dumped["world_model_delta_summary"] is None
