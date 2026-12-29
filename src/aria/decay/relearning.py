"""Re-learning gate — checks eligibility and starts re-learning."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from aria.decay.schema import KnowledgeState, KnowledgeUnit


class RelearningGate:
    MIN_CONFIDENCE = 0.2

    def check_eligibility(self, unit: KnowledgeUnit, context: dict[str, Any] | None = None) -> tuple[bool, str]:
        ctx = context or {}
        if unit.state != KnowledgeState.FORGOTTEN:
            return False, "Knowledge is not forgotten"
        if not ctx.get("explicit_relearn_request"):
            return False, "Explicit relearn request required"
        if not ctx.get("environment_stable", True):
            return False, "Environment not stable"
        trust = ctx.get("trust_level", 0.5)
        if trust < ctx.get("min_trust_for_relearning", 0.6):
            return False, "Insufficient trust level"
        if not ctx.get("fresh_successful_execution"):
            return False, "No fresh successful execution"
        return True, "Eligible"

    def start_relearning(self, unit: KnowledgeUnit) -> KnowledgeUnit:
        unit.state = KnowledgeState.RELEARNING
        unit.confidence = self.MIN_CONFIDENCE
        unit.metadata["relearning_started_at"] = datetime.now(UTC).isoformat()
        return unit


_gate: RelearningGate | None = None


def get_relearning_gate() -> RelearningGate:
    global _gate  # noqa: PLW0603
    if _gate is None:
        _gate = RelearningGate()
    return _gate
