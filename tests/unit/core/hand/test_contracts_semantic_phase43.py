from __future__ import annotations

from aria.core.hand.capability import CapabilityResult
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.schemas.execution import CapabilityCall, ExecutionContext, ExecutionResult


def test_build_execution_result_from_capability_result_preserves_backward_compat_with_semantic_defaults() -> None:
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://example.com"},
        context=ExecutionContext(trace_id="trace-43", step_id="step-43", session_id="sess-43"),
    )
    cap_result = CapabilityResult.ok({"status": "ok", "current_url": "https://example.com"})

    execution_result = build_execution_result_from_capability_result(
        call=call,
        capability_result=cap_result,
    )

    assert execution_result.success is True
    assert execution_result.semantic_success is True
    assert execution_result.semantic_score == 1.0
    assert execution_result.semantic_reason is None
    dumped = execution_result.model_dump(mode="json")
    assert dumped["semantic_success"] is True
    assert dumped["semantic_score"] == 1.0

def test_blocked_execution_is_not_semantically_successful_or_learning_eligible() -> None:
    result = ExecutionResult(call_id="call-blocked", success=False, status="blocked")
    result.mark_completed(success=False)
    assert result.semantic_success is False
    assert result.semantic_score == 0.0
    assert result.semantic_reason == "execution_failed"
    assert result.learning_eligible is False
    assert result.completed_at is not None


def test_executed_failure_remains_available_as_negative_learning_evidence() -> None:
    result = ExecutionResult(call_id="call-failed", success=False, status="failed")
    result.mark_completed(success=False)
    assert result.semantic_success is False
    assert result.semantic_score == 0.0
    assert result.learning_eligible is True
