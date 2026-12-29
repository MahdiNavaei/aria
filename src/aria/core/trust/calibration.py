"""Per-capability trust calibration with erosion and repair."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class CalibrationLevel(str, Enum):
    OBSERVE = "observe"
    ASSIST = "assist"
    ACT = "act"
    DELEGATE = "delegate"


_LEVEL_ORDER = {CalibrationLevel.OBSERVE: 0, CalibrationLevel.ASSIST: 1, CalibrationLevel.ACT: 2, CalibrationLevel.DELEGATE: 3}


class CapabilityTrust(BaseModel):
    capability: str
    current_level: CalibrationLevel
    default_level: CalibrationLevel
    min_level: CalibrationLevel = CalibrationLevel.OBSERVE
    max_level: CalibrationLevel = CalibrationLevel.DELEGATE
    score: float = Field(default=0.5, ge=0.0, le=1.0)
    consecutive_successes: int = 0
    last_error_at: datetime | None = None
    history: list[dict[str, Any]] = Field(default_factory=list)


class TrustCalibrationManager:
    """Per-capability trust calibration with erosion/repair."""

    def __init__(self) -> None:
        self._store: dict[str, CapabilityTrust] = {}
        self._erosion_amount = 0.1
        self._repair_amount = 0.02
        self._consecutive_bonus_threshold = 3
        self._consecutive_bonus_multiplier = 1.5
        self._cooldown_seconds = 300

    def get_trust(self, capability: str) -> CapabilityTrust:
        if capability not in self._store:
            self._store[capability] = CapabilityTrust(
                capability=capability,
                current_level=CalibrationLevel.ASSIST,
                default_level=CalibrationLevel.ASSIST,
            )
        return self._store[capability]

    def erode(self, capability: str, reason: str = "error", severity: float = 1.0) -> CapabilityTrust:
        trust = self.get_trust(capability)
        now = datetime.now(UTC)
        if trust.last_error_at and (now - trust.last_error_at).total_seconds() < self._cooldown_seconds:
            return trust
        amount = self._erosion_amount * severity
        trust.score = max(0.0, trust.score - amount)
        trust.consecutive_successes = 0
        trust.last_error_at = now
        trust.current_level = self._score_to_level(trust.score, trust.min_level, trust.max_level)
        trust.history.append({"action": "erode", "reason": reason, "amount": amount, "score": trust.score, "at": now.isoformat()})
        if len(trust.history) > 100:
            trust.history = trust.history[-100:]
        logger.info("Trust eroded", capability=capability, score=round(trust.score, 3), level=trust.current_level.value)
        return trust

    def repair(self, capability: str, reason: str = "success") -> CapabilityTrust:
        trust = self.get_trust(capability)
        trust.consecutive_successes += 1
        amount = self._repair_amount
        if trust.consecutive_successes >= self._consecutive_bonus_threshold:
            amount *= self._consecutive_bonus_multiplier
        trust.score = min(1.0, trust.score + amount)
        trust.current_level = self._score_to_level(trust.score, trust.min_level, trust.max_level)
        trust.history.append({"action": "repair", "reason": reason, "amount": amount, "score": trust.score, "at": datetime.now(UTC).isoformat()})
        if len(trust.history) > 100:
            trust.history = trust.history[-100:]
        return trust

    def override(self, capability: str, level: CalibrationLevel) -> CapabilityTrust:
        trust = self.get_trust(capability)
        if _LEVEL_ORDER[level] < _LEVEL_ORDER[trust.min_level] or _LEVEL_ORDER[level] > _LEVEL_ORDER[trust.max_level]:
            return trust
        trust.current_level = level
        trust.history.append({"action": "override", "level": level.value, "at": datetime.now(UTC).isoformat()})
        return trust

    def get_all(self) -> dict[str, CapabilityTrust]:
        return dict(self._store)

    @staticmethod
    def _score_to_level(score: float, min_level: CalibrationLevel, max_level: CalibrationLevel) -> CalibrationLevel:
        if score >= 0.75:
            lvl = CalibrationLevel.DELEGATE
        elif score >= 0.5:
            lvl = CalibrationLevel.ACT
        elif score >= 0.25:
            lvl = CalibrationLevel.ASSIST
        else:
            lvl = CalibrationLevel.OBSERVE
        if _LEVEL_ORDER[lvl] < _LEVEL_ORDER[min_level]:
            return min_level
        if _LEVEL_ORDER[lvl] > _LEVEL_ORDER[max_level]:
            return max_level
        return lvl


DEFAULT_CAPABILITY_TRUST: dict[str, CapabilityTrust] = {
    "form_fill": CapabilityTrust(capability="form_fill", current_level=CalibrationLevel.ACT, default_level=CalibrationLevel.ACT, max_level=CalibrationLevel.DELEGATE),
    "job_apply": CapabilityTrust(capability="job_apply", current_level=CalibrationLevel.ASSIST, default_level=CalibrationLevel.ASSIST, max_level=CalibrationLevel.ACT),
    "browser_navigation": CapabilityTrust(capability="browser_navigation", current_level=CalibrationLevel.ACT, default_level=CalibrationLevel.ACT, max_level=CalibrationLevel.DELEGATE),
    "screenshot_capture": CapabilityTrust(capability="screenshot_capture", current_level=CalibrationLevel.DELEGATE, default_level=CalibrationLevel.DELEGATE),
}


_manager: TrustCalibrationManager | None = None


def get_trust_calibration_manager() -> TrustCalibrationManager:
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = TrustCalibrationManager()
        for cap, trust in DEFAULT_CAPABILITY_TRUST.items():
            _manager._store[cap] = trust
    return _manager

