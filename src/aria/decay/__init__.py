"""Knowledge Decay & Forgetting System for ARIA."""

from __future__ import annotations

from typing import Any

from aria.decay.decay import DecayEngine, get_decay_engine
from aria.decay.forgetting import ForgettingEngine, get_forgetting_engine
from aria.decay.quarantine import QuarantineManager, get_quarantine_manager
from aria.decay.relearning import RelearningGate, get_relearning_gate
from aria.decay.schema import (
    DECAY_RULES,
    DecaySignal,
    ForgettingTrigger,
    KnowledgeCategory,
    KnowledgeState,
    KnowledgeUnit,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class KnowledgeDecayManager:
    """Coordinates decay, quarantine, forgetting, and re-learning."""

    def __init__(self) -> None:
        self.decay = get_decay_engine()
        self.quarantine = get_quarantine_manager()
        self.forgetting = get_forgetting_engine()
        self.relearning = get_relearning_gate()

    def process_decay_signal(self, unit: KnowledgeUnit, signal: DecaySignal, context: dict[str, Any] | None = None) -> KnowledgeUnit:
        unit = self.decay.apply_decay(unit, signal, context)
        if self.quarantine.check_quarantine(unit):
            unit = self.quarantine.quarantine(unit)
        return unit

    def process_forgetting_trigger(self, unit: KnowledgeUnit, trigger: ForgettingTrigger, context: dict[str, Any] | None = None) -> KnowledgeUnit:
        if self.forgetting.check_trigger(unit, trigger, context):
            unit = self.forgetting.forget(unit, trigger, context)
        return unit

    def process_relearning(self, unit: KnowledgeUnit, context: dict[str, Any] | None = None) -> tuple[bool, KnowledgeUnit]:
        ok, reason = self.relearning.check_eligibility(unit, context)
        if ok:
            unit = self.relearning.start_relearning(unit)
        return ok, unit


_mgr: KnowledgeDecayManager | None = None


def get_knowledge_decay_manager() -> KnowledgeDecayManager:
    global _mgr  # noqa: PLW0603
    if _mgr is None:
        _mgr = KnowledgeDecayManager()
    return _mgr


__all__ = [
    "DECAY_RULES", "DecayEngine", "DecaySignal", "ForgettingEngine", "ForgettingTrigger",
    "KnowledgeCategory", "KnowledgeDecayManager", "KnowledgeState", "KnowledgeUnit",
    "QuarantineManager", "RelearningGate",
    "get_decay_engine", "get_forgetting_engine", "get_knowledge_decay_manager",
    "get_quarantine_manager", "get_relearning_gate",
]
