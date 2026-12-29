from __future__ import annotations

from aria.core.hand.evidence_pack import build_execution_evidence_pack, validate_evidence_pack
from aria.core.schemas.execution import CapabilityCall, ExecutionContext, ExecutionResult


def test_phase5_evidence_pack_contains_mandatory_fields() -> None:
    call = CapabilityCall(
        capability="web.click",
        parameters={"text": "Apply"},
        context=ExecutionContext(trace_id="trace-1", step_id="step-1", session_id="sess-1"),
    )
    result = ExecutionResult(call_id=call.call_id, success=True, status="completed", result={"ok": True})
    result.mark_completed(success=True)

    pack = build_execution_evidence_pack(
        call=call,
        execution_result=result,
        before_state={"before_url": "https://www.linkedin.com/jobs/view/1"},
        parameters={"text": "Apply"},
        policy_evaluation={"decision": "allow"},
        sandbox={"allowed": True},
        trust={"tier": "high"},
        artifact_refs=[{"ref": "shot1", "ref_type": "screenshot"}],
    )

    payload = pack.model_dump(mode="json")
    assert payload["intent"]["trace_id"] == "trace-1"
    assert payload["outcome"]["success"] is True
    assert isinstance(payload["evidence_hash"], str)
    assert validate_evidence_pack(pack) == []
