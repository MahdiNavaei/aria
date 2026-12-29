"""Forgetting engine — executes forgetting actions for deprecated knowledge."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from aria.decay.schema import DECAY_RULES, ForgettingTrigger, KnowledgeState, KnowledgeUnit
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ForgettingEngine:
    def check_trigger(self, unit: KnowledgeUnit, trigger: ForgettingTrigger, context: dict[str, Any] | None = None) -> bool:
        ctx = context or {}
        rule = DECAY_RULES.get(unit.category)
        if not rule:
            return False
        if trigger == ForgettingTrigger.CONFIDENCE_THRESHOLD:
            return unit.confidence < rule.threshold_forget
        if trigger == ForgettingTrigger.QUARANTINE_DURATION:
            return unit.failure_count >= ctx.get("quarantine_duration_executions", 10)
        if trigger == ForgettingTrigger.MODEL_DEPRECATED:
            return bool(ctx.get("model_deprecated"))
        if trigger == ForgettingTrigger.USER_RESET:
            return bool(ctx.get("user_reset"))
        if trigger == ForgettingTrigger.EXPLICIT_FORGET:
            return bool(ctx.get("explicit_forget"))
        if trigger == ForgettingTrigger.STORAGE_PRESSURE:
            return bool(ctx.get("storage_pressure"))
        if trigger == ForgettingTrigger.PRIVACY_REQUEST:
            return bool(ctx.get("privacy_request"))
        return False

    def forget(self, unit: KnowledgeUnit, trigger: ForgettingTrigger, context: dict[str, Any] | None = None) -> KnowledgeUnit:
        unit.state = KnowledgeState.FORGOTTEN
        unit.metadata["forgotten_at"] = datetime.now(UTC).isoformat()
        unit.metadata["forgetting_trigger"] = trigger.value
        logger.info("Knowledge forgotten", id=unit.knowledge_id, trigger=trigger.value)

        # Audit logging
        self._log_forgetting(unit, trigger)

        return unit

    @staticmethod
    def _log_forgetting(unit: KnowledgeUnit, trigger: ForgettingTrigger) -> None:
        """Log forgetting action to audit trail."""
        try:
            from aria.utils.audit import get_audit_logger  # noqa: PLC0415
            audit = get_audit_logger()
            audit.log_forgetting(
                category=unit.category.value,
                trigger=trigger.value,
                action="forget",
                unit_id=unit.knowledge_id,
                reversible=unit.state != KnowledgeState.FORGOTTEN,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Failed to write forgetting audit entry",
                unit_id=unit.knowledge_id,
                trigger=trigger.value,
                error=str(exc),
            )


    def compute_forgetting_completeness(
        self,
        units: list[KnowledgeUnit],
        forgotten_ids: set[str],
    ) -> dict[str, float]:
        """Compute forgetting completeness metrics.

        Based on Federated Forgetting paper (2025) targeting 92%+ completeness.

        Returns dict with:
            - completeness: fraction of units successfully forgotten (target: >= 0.92)
            - accuracy_retained: fraction of remaining knowledge still accurate (target: >= 0.91)
            - compliance_score: overall GDPR compliance estimate
        """
        if not units:
            return {"completeness": 1.0, "accuracy_retained": 1.0, "compliance_score": 1.0}

        total_targeted = len([u for u in units if u.knowledge_id in forgotten_ids])
        actually_forgotten = len([
            u for u in units
            if u.knowledge_id in forgotten_ids and u.state == KnowledgeState.FORGOTTEN
        ])

        completeness = actually_forgotten / max(1, total_targeted)

        remaining = [u for u in units if u.state == KnowledgeState.ACTIVE]
        if remaining:
            healthy = len([u for u in remaining if u.confidence >= 0.5])
            accuracy_retained = healthy / len(remaining)
        else:
            accuracy_retained = 1.0

        compliance_score = completeness * 0.6 + accuracy_retained * 0.4

        return {
            "completeness": round(completeness, 3),
            "accuracy_retained": round(accuracy_retained, 3),
            "compliance_score": round(compliance_score, 3),
            "target_met": completeness >= 0.92,
        }


_eng: ForgettingEngine | None = None


def get_forgetting_engine() -> ForgettingEngine:
    global _eng  # noqa: PLW0603
    if _eng is None:
        _eng = ForgettingEngine()
    return _eng
