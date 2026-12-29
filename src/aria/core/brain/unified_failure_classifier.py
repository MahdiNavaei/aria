"""Unified failure/outcome classification (deterministic, additive-only)."""

from __future__ import annotations

from typing import Any

from aria.core.brain.state import AgentState
from aria.core.schemas.execution import ErrorCategory, ExecutionResult, UnifiedFailureType


_PLANNER_ERROR_CODES = {
    "planner_low_confidence",
    "todo_quality_failed",
    "plan_parse_failed",
    "plan_contract_failed",
    "invalid_params",
    "unknown_capability",
}


def classify_unified_failure(
    execution_result: ExecutionResult,
    planner_context: dict[str, Any] | None,
    state: AgentState,
) -> UnifiedFailureType:
    """Return domain-agnostic failure/outcome classification without mutating state."""
    _ = state
    planner_code = _planner_code(planner_context)
    if planner_code and _is_planner_error_code(planner_code):
        return UnifiedFailureType.PLAN_ERROR

    payload = execution_result.result if isinstance(execution_result.result, dict) else {}

    if _anti_bot_detected(payload):
        return UnifiedFailureType.EXTERNAL_BLOCK

    if not bool(execution_result.success):
        category = execution_result.error.category if execution_result.error is not None else ErrorCategory.UNKNOWN
        if category in {ErrorCategory.NETWORK, ErrorCategory.TIMEOUT}:
            return UnifiedFailureType.ENVIRONMENT_MISMATCH
        if category in {ErrorCategory.PERMISSION, ErrorCategory.TRUST_BLOCKED}:
            return UnifiedFailureType.EXTERNAL_BLOCK
        if category == ErrorCategory.VALIDATION:
            return UnifiedFailureType.PLAN_ERROR
        return UnifiedFailureType.PLAN_ERROR

    if bool(execution_result.success) and not bool(getattr(execution_result, "semantic_success", True)):
        semantic_reason = str(getattr(execution_result, "semantic_reason", "") or "").strip().lower()
        if semantic_reason == "structured_output_empty":
            return UnifiedFailureType.SEMANTIC_EMPTY_SUCCESS
        if semantic_reason in {"side_effect_not_observed", "generated_content_empty"}:
            return UnifiedFailureType.SIDE_EFFECT_NOT_OBSERVED
        return UnifiedFailureType.STRUCTURAL_AMBIGUITY

    return UnifiedFailureType.NONE


def _anti_bot_detected(payload: dict[str, Any]) -> bool:
    return bool(payload.get("anti_bot_detected"))


def _planner_code(planner_context: dict[str, Any] | None) -> str:
    if not isinstance(planner_context, dict):
        return ""
    for key in ("planner_error_code", "error_code", "planner_reason_code", "code"):
        value = planner_context.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return ""


def _is_planner_error_code(code: str) -> bool:
    if code in _PLANNER_ERROR_CODES:
        return True
    return (
        code.startswith("planner_")
        or "parse" in code
        or "contract" in code
        or "low_confidence" in code
    )

