"""Canonical execution contracts and Hand normalization helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from aria.core.hand.capability import CapabilityResult
from aria.core.schemas.execution import (
    CapabilityCall,
    ErrorCategory,
    ExecutionConfig,
    ExecutionContext,
    ExecutionError,
    ExecutionResult,
    Observation,
)

TRANSIENT_ERROR_MARKERS = (
    "timeout",
    "timed out",
    "temporarily unavailable",
    "connection reset",
    "connection closed",
    "network",
    "proxy",
)


def categorize_error(error_message: str | None) -> ErrorCategory:
    """Map raw adapter error text to normalized execution category."""
    message = str(error_message or "").strip().lower()
    if not message:
        return ErrorCategory.UNKNOWN
    if any(marker in message for marker in TRANSIENT_ERROR_MARKERS):
        if "timeout" in message or "timed out" in message:
            return ErrorCategory.TIMEOUT
        return ErrorCategory.NETWORK
    if "not found" in message or "missing" in message:
        return ErrorCategory.ELEMENT_NOT_FOUND
    if "permission" in message or "forbidden" in message:
        return ErrorCategory.PERMISSION
    if "validation" in message or "invalid" in message:
        return ErrorCategory.VALIDATION
    if "trust" in message or "blocked" in message:
        return ErrorCategory.TRUST_BLOCKED
    return ErrorCategory.UNKNOWN


def build_execution_result_from_capability_result(
    *,
    call: CapabilityCall,
    capability_result: CapabilityResult,
    started_at: datetime | None = None,
    status: str | None = None,
) -> ExecutionResult:
    """Normalize CapabilityResult into canonical ExecutionResult."""
    payload = dict(capability_result.data) if isinstance(capability_result.data, dict) else {}
    observation = Observation(
        screenshot_ref=capability_result.screenshot_ref or payload.get("screenshot_ref"),
        current_url=payload.get("current_url") or payload.get("page_url") or payload.get("url"),
        blockers=payload.get("blockers") or [],
        window_title=payload.get("window_title"),
        process_name=payload.get("process_name"),
    )
    result = ExecutionResult(
        call_id=call.call_id,
        success=bool(capability_result.success),
        status=status or ("completed" if capability_result.success else "failed"),
        result=payload or None,
        error=(
            None
            if capability_result.success
            else ExecutionError(
                code="EXECUTION_FAILED",
                message=str(capability_result.error or "Capability execution failed"),
                recoverable=True,
                category=categorize_error(capability_result.error),
            )
        ),
        observation=observation,
        started_at=started_at or datetime.now(UTC),
    )
    result.mark_completed(success=capability_result.success)
    return result


__all__ = [
    "CapabilityCall",
    "ErrorCategory",
    "ExecutionConfig",
    "ExecutionContext",
    "ExecutionError",
    "ExecutionResult",
    "Observation",
    "build_execution_result_from_capability_result",
    "categorize_error",
]

