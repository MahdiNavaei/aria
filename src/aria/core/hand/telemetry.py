"""Structured telemetry helpers for Hand execution boundary."""

from __future__ import annotations

from typing import Any

from aria.core.schemas.execution import CapabilityCall
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HandSecurityCode:
    """Standard security/decision codes emitted by Hand."""

    HAND_SSRF_BLOCKED = "HAND_SSRF_BLOCKED"
    HAND_DOMAIN_VIOLATION = "HAND_DOMAIN_VIOLATION"
    HAND_IDEMPOTENCY_HIT = "HAND_IDEMPOTENCY_HIT"
    HAND_DESKTOP_AMBIGUOUS_UIREF = "HAND_DESKTOP_AMBIGUOUS_UIREF"
    HAND_UAC_DETECTED = "HAND_UAC_DETECTED"
    HAND_SIDE_EFFECT_REQUIRES_HITL = "HAND_SIDE_EFFECT_REQUIRES_HITL"
    HAND_SANDBOX_BLOCKED = "HAND_SANDBOX_BLOCKED"
    HAND_TRUST_SCORE_BLOCKED = "HAND_TRUST_SCORE_BLOCKED"
    HAND_REMOTE_RUNNER_DELEGATED = "HAND_REMOTE_RUNNER_DELEGATED"
    HAND_EVIDENCE_PACK_MISSING = "HAND_EVIDENCE_PACK_MISSING"


class HandTelemetry:
    """Emit normalized Hand telemetry with correlation identifiers."""

    @staticmethod
    async def emit_security(
        *,
        call: CapabilityCall,
        code: str,
        message: str,
        reason_code: str | None = None,
        rationale: str | None = None,
        evidence_ref: str | None = None,
        extra_context: dict[str, Any] | None = None,
    ) -> None:
        context = {
            "trace_id": call.context.trace_id,
            "session_id": call.context.session_id,
            "step_id": call.context.step_id,
            "call_id": call.call_id,
            "attempt": call.context.attempt,
            "capability": call.capability,
        }
        if call.idempotency_key:
            context["idempotency_key"] = call.idempotency_key
        if reason_code:
            context["reason_code"] = reason_code
        if rationale:
            context["rationale"] = rationale
        if evidence_ref:
            context["evidence_ref"] = evidence_ref
        context.update(dict(extra_context or {}))
        try:
            await EventEmitter.emit(
                EventType.AGENT_ERROR,
                {
                    "severity": "error",
                    "code": code,
                    "message": message,
                    "context": context,
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to emit hand security telemetry", error=str(exc), code=code)

    @staticmethod
    async def emit_info(
        *,
        event_type: EventType,
        call: CapabilityCall,
        payload: dict[str, Any],
    ) -> None:
        envelope = {
            **dict(payload or {}),
            "trace_id": call.context.trace_id,
            "session_id": call.context.session_id,
            "step_id": call.context.step_id,
            "call_id": call.call_id,
            "attempt": call.context.attempt,
        }
        if call.idempotency_key:
            envelope["idempotency_key"] = call.idempotency_key
        try:
            await EventEmitter.emit(event_type, envelope)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to emit hand telemetry", error=str(exc), event_type=str(event_type))


__all__ = [
    "HandSecurityCode",
    "HandTelemetry",
]
