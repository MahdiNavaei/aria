"""Quarantine manager — blocks auto-execution of low-confidence knowledge."""

from __future__ import annotations

from datetime import UTC, datetime

from aria.decay.schema import DECAY_RULES, KnowledgeState, KnowledgeUnit


class QuarantineManager:
    def check_quarantine(self, unit: KnowledgeUnit) -> bool:
        rule = DECAY_RULES.get(unit.category)
        return rule is not None and unit.confidence < rule.threshold_quarantine

    def quarantine(self, unit: KnowledgeUnit) -> KnowledgeUnit:
        unit.state = KnowledgeState.QUARANTINED
        unit.metadata["quarantined_at"] = datetime.now(UTC).isoformat()
        unit.metadata["quarantine_reason"] = f"confidence={unit.confidence:.2f}"
        return unit

    def is_auto_executable(self, unit: KnowledgeUnit) -> bool:
        return unit.state not in {KnowledgeState.QUARANTINED, KnowledgeState.FORGOTTEN}

    def allow_hitl_execution(self, unit: KnowledgeUnit) -> bool:
        return unit.state in {KnowledgeState.ACTIVE, KnowledgeState.DECAYING, KnowledgeState.QUARANTINED}


_mgr: QuarantineManager | None = None


def get_quarantine_manager() -> QuarantineManager:
    global _mgr  # noqa: PLW0603
    if _mgr is None:
        _mgr = QuarantineManager()
    return _mgr
