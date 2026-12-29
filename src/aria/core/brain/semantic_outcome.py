"""Semantic outcome annotations for execution results.

This module is intentionally read-only with respect to side effects:
it only annotates ExecutionResult semantic fields.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from aria.core.schemas.execution import ExecutionResult

if TYPE_CHECKING:
    from aria.core.brain.state import AgentState


_COLLECTION_KEYS = (
    "offers",
    "rows",
    "items",
    "records",
    "entries",
)
_TEXT_KEYS = (
    "content",
    "text",
    "body",
    "document_content",
    "markdown",
)
_FILE_SIZE_BEFORE_KEYS = ("file_size_before", "bytes_before", "size_before")
_FILE_SIZE_AFTER_KEYS = ("file_size_after", "bytes_after", "size_after")


def evaluate_semantic_outcome(result: ExecutionResult, state: AgentState) -> ExecutionResult:
    """Annotate semantic success fields without changing execution side-effects."""
    payload = result.result if isinstance(result.result, dict) else {}
    capability = _resolve_capability(state, payload)
    expected_output_keys = _resolve_expected_output_keys(state)
    summary = _build_summary(
        capability=capability,
        payload=payload,
        execution_success=bool(result.success),
        expected_output_keys=expected_output_keys,
    )

    if not result.success:
        result.semantic_success = False
        result.semantic_score = 0.0
        result.semantic_reason = "execution_failed"
        result.structured_outcome_summary = summary
        return result

    capability_lower = capability.lower()

    if _is_empty_structured_success(capability_lower, payload):
        result.semantic_success = False
        result.semantic_score = 0.0
        result.semantic_reason = "structured_output_empty"
        result.structured_outcome_summary = summary
        return result

    if _is_empty_document_like_success(capability_lower, payload):
        result.semantic_success = False
        result.semantic_score = 0.0
        result.semantic_reason = "generated_content_empty"
        result.structured_outcome_summary = summary
        return result

    if _is_unchanged_file_side_effect(capability_lower, payload):
        result.semantic_success = False
        result.semantic_score = 0.0
        result.semantic_reason = "side_effect_not_observed"
        result.structured_outcome_summary = summary
        return result

    if _is_cli_empty_when_structured_expected(capability_lower, payload, expected_output_keys):
        result.semantic_success = False
        result.semantic_score = 0.0
        result.semantic_reason = "cli_empty_output_with_structured_expectation"
        result.structured_outcome_summary = summary
        return result

    result.semantic_success = True
    result.semantic_score = 1.0
    result.semantic_reason = None
    result.structured_outcome_summary = summary
    return result


def _resolve_capability(state: AgentState, payload: dict[str, Any]) -> str:
    override = _state_str(state, "_semantic_eval_capability")
    if override:
        return override

    plan = state.get("plan") if isinstance(state, dict) else None
    try:
        current_step = plan.current_step if plan is not None else None
    except Exception:
        current_step = None
    step_cap = str(getattr(current_step, "capability", "") or "").strip()
    if step_cap:
        return step_cap

    last_action = state.get("last_action") if isinstance(state, dict) else None
    if isinstance(last_action, dict):
        action_cap = str(last_action.get("capability") or "").strip()
        if action_cap:
            return action_cap

    payload_cap = str(payload.get("capability") or "").strip()
    return payload_cap


def _resolve_expected_output_keys(state: AgentState) -> list[str]:
    raw = state.get("_semantic_eval_expected_output_keys") if isinstance(state, dict) else None
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        text = str(item or "").strip()
        if text:
            out.append(text)
    return out


def _is_empty_structured_success(capability: str, payload: dict[str, Any]) -> bool:
    if not payload:
        return False

    if "offers" in payload and isinstance(payload.get("offers"), list):
        return len(payload.get("offers") or []) == 0

    if capability == "brain.validate_offers":
        valid = payload.get("valid")
        try:
            return int(valid) == 0
        except (TypeError, ValueError):
            return False

    candidate_keys = [key for key in _COLLECTION_KEYS if key in payload and isinstance(payload.get(key), list)]
    if not candidate_keys:
        return False
    return all(len(payload.get(key) or []) == 0 for key in candidate_keys)


def _is_empty_document_like_success(capability: str, payload: dict[str, Any]) -> bool:
    if not payload:
        return False
    if not (
        capability.startswith("document.")
        or "word" in capability
        or capability.startswith("brain.write_")
    ):
        return False

    present_text_keys = [key for key in _TEXT_KEYS if key in payload]
    if not present_text_keys:
        return False

    values = [str(payload.get(key) or "").strip() for key in present_text_keys]
    return all(value == "" for value in values)


def _is_unchanged_file_side_effect(capability: str, payload: dict[str, Any]) -> bool:
    if not payload:
        return False
    if not (
        capability.startswith("desktop.")
        or capability.startswith("document.")
        or capability.startswith("cli.")
        or capability.startswith("cursor.")
        or capability.startswith("brain.write_")
    ):
        return False

    before = _first_numeric(payload, _FILE_SIZE_BEFORE_KEYS)
    after = _first_numeric(payload, _FILE_SIZE_AFTER_KEYS)
    if before is None or after is None:
        return False
    return before == after


def _is_cli_empty_when_structured_expected(
    capability: str,
    payload: dict[str, Any],
    expected_output_keys: list[str],
) -> bool:
    if not capability.startswith("cli."):
        return False
    if not expected_output_keys and not bool(payload.get("structured_expected")):
        return False
    stdout = str(payload.get("stdout") or "").strip()
    structured = payload.get("structured")
    if isinstance(structured, dict) and structured:
        return False
    return stdout == ""


def _build_summary(
    *,
    capability: str,
    payload: dict[str, Any],
    execution_success: bool,
    expected_output_keys: list[str],
) -> dict[str, Any]:
    candidate_collections = {
        key: len(value)
        for key in _COLLECTION_KEYS
        if isinstance((value := payload.get(key)), list)
    }
    text_lengths = {
        key: len(str(payload.get(key) or "").strip())
        for key in _TEXT_KEYS
        if key in payload
    }
    return {
        "capability": capability,
        "execution_success": bool(execution_success),
        "payload_type": "dict" if isinstance(payload, dict) else type(payload).__name__,
        "payload_keys": sorted(payload.keys()),
        "collection_lengths": candidate_collections,
        "text_lengths": text_lengths,
        "stdout_length": len(str(payload.get("stdout") or "").strip()) if "stdout" in payload else None,
        "expected_output_keys": expected_output_keys,
        "file_size_before": _first_numeric(payload, _FILE_SIZE_BEFORE_KEYS),
        "file_size_after": _first_numeric(payload, _FILE_SIZE_AFTER_KEYS),
    }


def _first_numeric(payload: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        try:
            if value is not None and str(value).strip():
                return int(float(str(value)))
        except (TypeError, ValueError):
            continue
    return None


def _state_str(state: AgentState, key: str) -> str:
    value = state.get(key) if isinstance(state, dict) else None
    return str(value or "").strip()

