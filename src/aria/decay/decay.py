"""Decay engine — applies confidence decay to knowledge units."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from aria.decay.schema import DECAY_RULES, DecaySignal, KnowledgeState, KnowledgeUnit
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DecayEngine:
    """Apply confidence decay based on signals and curves."""

    def apply_decay(self, unit: KnowledgeUnit, signal: DecaySignal, context: dict[str, Any] | None = None) -> KnowledgeUnit:
        rule = DECAY_RULES.get(unit.category)
        if not rule or signal not in rule.signals:
            return unit

        if rule.decay_curve == "linear":
            unit.confidence = max(rule.threshold_forget, unit.confidence - rule.decay_rate)
        elif rule.decay_curve == "exponential":
            unit.confidence = max(rule.threshold_forget, unit.confidence * (1 - rule.decay_rate))
        elif rule.decay_curve == "step":
            unit.confidence = max(rule.threshold_forget, unit.confidence - rule.decay_rate * 2)

        if signal not in unit.decay_signals:
            unit.decay_signals.append(signal)

        if unit.confidence < rule.threshold_quarantine:
            unit.state = KnowledgeState.DECAYING

        unit.last_validated = datetime.now(UTC)
        logger.debug("Decay applied", id=unit.knowledge_id, confidence=round(unit.confidence, 3))
        return unit

    def check_time_decay(self, unit: KnowledgeUnit, max_age_days: int = 90) -> DecaySignal | None:
        if not unit.last_validated:
            return DecaySignal.TIME_BASED
        if (datetime.now(UTC) - unit.last_validated) > timedelta(days=max_age_days):
            return DecaySignal.TIME_BASED
        return None


_engine: DecayEngine | None = None


def get_decay_engine() -> DecayEngine:
    global _engine  # noqa: PLW0603
    if _engine is None:
        _engine = DecayEngine()
    return _engine
