from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def test_build_execution_result_from_capability_result_preserves_structural_defaults() -> None:
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(trace_id="trace-45", step_id="step-45", session_id="sess-45"),
    )
    cap_result = CapabilityResult.ok({"status": "ok", "current_url": "https://example.com"})

    execution_result = build_execution_result_from_capability_result(call=call, capability_result=cap_result)

    assert execution_result.structured_observation is None
    assert execution_result.structure_representation is None
    assert execution_result.inferred_schema is None
    assert execution_result.drift_report is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["structured_observation"] is None
    assert dumped["structure_representation"] is None
    assert dumped["inferred_schema"] is None
    assert dumped["drift_report"] is None

