from __future__ import annotations

from aria.core.brain.semantic_outcome import evaluate_semantic_outcome
from aria.core.brain.state import create_initial_state
from aria.core.brain.unified_failure_classifier import classify_unified_failure
from aria.core.schemas.execution import (
    ErrorCategory,
    ExecutionError,
    ExecutionResult,
    UnifiedFailureType,
)


def _state(capability: str = "web.navigate") -> dict:
    state = create_initial_state("sess-44", "user-44", "phase44", "generic")
    state["_semantic_eval_capability"] = capability
    state["_semantic_eval_expected_output_keys"] = []
    return state


def _result(
    *,
    success: bool,
    payload: dict | None = None,
    error_category: ErrorCategory | None = None,
    error_code: str = "EXECUTION_FAILED",
    error_message: str = "failed",
) -> ExecutionResult:
    result = ExecutionResult(
        call_id="call-44",
        success=success,
        status="completed" if success else "failed",
        result=payload or {},
        error=(
            None
            if success
            else ExecutionError(
                code=error_code,
                message=error_message,
                recoverable=True,
                category=error_category or ErrorCategory.UNKNOWN,
            )
        ),
    )
    result.mark_completed(success=success)
    return result


def test_execution_error_network_maps_to_environment_mismatch() -> None:
    state = _state()
    result = _result(success=False, error_category=ErrorCategory.NETWORK)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.ENVIRONMENT_MISMATCH


def test_execution_error_trust_blocked_maps_to_external_block() -> None:
    state = _state()
    result = _result(success=False, error_category=ErrorCategory.TRUST_BLOCKED)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.EXTERNAL_BLOCK


def test_semantic_empty_success_maps_to_semantic_empty_success() -> None:
    state = _state("brain.extract_and_persist_offers")
    result = _result(success=True, payload={"offers": []})
    result = evaluate_semantic_outcome(result, state)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.SEMANTIC_EMPTY_SUCCESS


def test_side_effect_not_observed_maps_to_side_effect_not_observed() -> None:
    state = _state("desktop.save_file")
    result = _result(success=True, payload={"file_size_before": 12, "file_size_after": 12})
    result = evaluate_semantic_outcome(result, state)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.SIDE_EFFECT_NOT_OBSERVED


def test_planner_low_confidence_context_maps_to_plan_error() -> None:
    state = _state()
    result = _result(success=False, error_category=ErrorCategory.VALIDATION)
    assert (
        classify_unified_failure(result, {"planner_error_code": "planner_low_confidence"}, state)
        == UnifiedFailureType.PLAN_ERROR
    )


def test_anti_bot_detected_maps_to_external_block() -> None:
    state = _state()
    result = _result(success=False, payload={"anti_bot_detected": True}, error_category=ErrorCategory.UNKNOWN)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.EXTERNAL_BLOCK


def test_cross_domain_web_empty_extraction_classification() -> None:
    state = _state("web.extract")
    result = evaluate_semantic_outcome(_result(success=True, payload={"offers": []}), state)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.SEMANTIC_EMPTY_SUCCESS


def test_cross_domain_desktop_unchanged_file_write_classification() -> None:
    state = _state("desktop.save_file")
    result = evaluate_semantic_outcome(
        _result(success=True, payload={"file_size_before": 100, "file_size_after": 100, "file_path": "x.txt"}),
        state,
    )
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.SIDE_EFFECT_NOT_OBSERVED


def test_cross_domain_cli_empty_structured_expected_classification() -> None:
    state = _state("cli.run")
    state["_semantic_eval_expected_output_keys"] = ["records"]
    result = evaluate_semantic_outcome(_result(success=True, payload={"stdout": "", "structured": {}}), state)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.STRUCTURAL_AMBIGUITY


def test_cross_domain_document_empty_content_classification() -> None:
    state = _state("document.word.generate")
    result = evaluate_semantic_outcome(_result(success=True, payload={"content": "   "}), state)
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.SIDE_EFFECT_NOT_OBSERVED


def test_cross_domain_vendor_api_validation_error_classification() -> None:
    state = _state("vendor.api.call")
    result = _result(success=False, error_category=ErrorCategory.VALIDATION, error_code="INVALID_VENDOR_RESPONSE")
    assert classify_unified_failure(result, None, state) == UnifiedFailureType.PLAN_ERROR
