"""Constraint evaluators for ETAC routing decisions."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from aria.core.trust.envelope import TrustEnvelope
from aria.routing.capabilities import RoutingCapability, Tool
from aria.routing.intent import Intent, UIKnowledge
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RejectionReason(BaseModel):
    """Reason a tool/capability was rejected."""

    constraint_type: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"constraint_type": self.constraint_type, "message": self.message, "details": self.details}


class ConstraintResult(BaseModel):
    """Result of constraint evaluation."""

    passed: bool
    rejection_reason: RejectionReason | None = None


# ---------------------------------------------------------------------------
# Individual constraint checks
# ---------------------------------------------------------------------------

_LEVEL_ORDER = {"low": 0, "medium": 1, "high": 2}


def _check_trust(cap: RoutingCapability, envelope: TrustEnvelope) -> ConstraintResult:
    current = _LEVEL_ORDER.get(envelope.level.value, 0)
    required = _LEVEL_ORDER.get(cap.min_trust_level, 0)
    if current < required:
        return ConstraintResult(
            passed=False,
            rejection_reason=RejectionReason(
                constraint_type="TRUST_LEVEL",
                message=f"Trust {envelope.level.value} insufficient for {cap.capability_id} (needs {cap.min_trust_level})",
                details={"current_trust": envelope.level.value, "required_trust": cap.min_trust_level},
            ),
        )
    return ConstraintResult(passed=True)


def _check_preconditions(intent: Intent, cap: RoutingCapability) -> ConstraintResult:
    for pre in cap.preconditions:
        if pre == "element_located":
            if intent.ui_knowledge == UIKnowledge.UNKNOWN and not intent.target_uiref_id:
                return ConstraintResult(
                    passed=False,
                    rejection_reason=RejectionReason(
                        constraint_type="PRECONDITION",
                        message=f"Precondition '{pre}' not met: UI element not located",
                        details={"precondition": pre},
                    ),
                )
        elif pre == "generation_prompt_provided":
            if not intent.generation_prompt:
                return ConstraintResult(
                    passed=False,
                    rejection_reason=RejectionReason(
                        constraint_type="PRECONDITION",
                        message=f"Precondition '{pre}' not met: no generation prompt",
                        details={"precondition": pre},
                    ),
                )
    return ConstraintResult(passed=True)


def _check_ui_knowledge(intent: Intent, cap: RoutingCapability) -> ConstraintResult:
    if cap.tool == Tool.HAND and cap.capability_id in {"hand.click", "hand.fill"}:
        if intent.ui_knowledge == UIKnowledge.UNKNOWN and not intent.target_uiref_id:
            return ConstraintResult(
                passed=False,
                rejection_reason=RejectionReason(
                    constraint_type="UI_UNKNOWN",
                    message="Hand interaction requires UI knowledge",
                    details={"ui_knowledge": intent.ui_knowledge.value, "has_uiref": bool(intent.target_uiref_id)},
                ),
            )
    return ConstraintResult(passed=True)


async def _check_safety(intent: Intent, cap: RoutingCapability) -> ConstraintResult:
    try:
        from aria.core.safety import get_safety_gate  # noqa: PLC0415

        gate = get_safety_gate()
        is_safe = await gate.check_action(
            action_type=cap.capability_id,
            parameters={},
            context={"domain": intent.domain},
        )
        if not is_safe:
            return ConstraintResult(
                passed=False,
                rejection_reason=RejectionReason(
                    constraint_type="SAFETY",
                    message=f"{cap.capability_id} blocked by safety gate",
                    details={"capability": cap.capability_id},
                ),
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Safety gate unavailable during routing evaluation; failing closed",
            capability=cap.capability_id,
            domain=intent.domain,
            error=str(exc),
        )
        return ConstraintResult(
            passed=False,
            rejection_reason=RejectionReason(
                constraint_type="SAFETY_UNAVAILABLE",
                message=f"{cap.capability_id} rejected because routing safety evaluation is unavailable",
                details={"capability": cap.capability_id, "domain": intent.domain},
            ),
        )
    return ConstraintResult(passed=True)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def evaluate_constraints(
    intent: Intent,
    capability: RoutingCapability,
    trust_envelope: TrustEnvelope,
) -> ConstraintResult:
    """Evaluate all constraints for a capability. First failure short-circuits."""
    for check in (
        lambda: _check_trust(capability, trust_envelope),
        lambda: _check_preconditions(intent, capability),
        lambda: _check_ui_knowledge(intent, capability),
    ):
        result = check()
        if not result.passed:
            return result

    safety = await _check_safety(intent, capability)
    if not safety.passed:
        return safety

    return ConstraintResult(passed=True)
