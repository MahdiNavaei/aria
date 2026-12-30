"""Trust Envelope — runtime confidence control for ARIA."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, Field

from aria.core.task_scope import active_task_scope, current_task_scope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TrustLevel(str, Enum):
    """Trust levels constraining agent autonomy."""

    HIGH = "high"      # Full autonomy, active learning
    MEDIUM = "medium"  # Cautious execution, validated learning
    LOW = "low"        # Read-only, no learning, always ask human


class TrustState(BaseModel):
    """Mutable runtime state of the Trust Envelope."""

    level: TrustLevel = TrustLevel.MEDIUM

    environment_confidence: float = 0.5
    skill_confidence: float = 0.5
    execution_confidence: float = 0.5
    composite_score: float = 0.5

    level_history: list[dict[str, Any]] = Field(default_factory=list)
    last_evaluation: datetime | None = None

    last_failure_at: datetime | None = None
    consecutive_successes: int = 0
    consecutive_failures: int = 0

    current_domain: str | None = None
    current_session_id: str | None = None

    def record_level_change(self, new_level: TrustLevel) -> None:
        if new_level != self.level:
            self.level_history.append({
                "timestamp": datetime.now(UTC).isoformat(),
                "old_level": self.level.value,
                "new_level": new_level.value,
            })
            self.level = new_level
            if len(self.level_history) > 100:
                self.level_history = self.level_history[-100:]


class TrustEnvelope:
    """Runtime Trust Envelope — self-regulation mechanism.

    Monitors trust signals, evaluates a composite trust level,
    and exposes constraints that the Brain / Hand must obey.
    """

    def __init__(self) -> None:
        self._state = TrustState()
        self._signal_collectors: list[Callable[[], Awaitable[dict[str, float]]]] = []
        self._level_callbacks: list[Callable[[TrustLevel], Awaitable[None]]] = []

        # Load config from trust.yaml (with hardcoded fallbacks)
        cfg = self._load_config()
        self._high_threshold = cfg.get("high_threshold", 0.75)
        self._low_threshold = cfg.get("low_threshold", 0.35)
        self._confidence_decay_per_hour = cfg.get("confidence_decay_per_hour", 0.02)
        self._failure_penalty = cfg.get("failure_penalty", 0.15)
        self._success_boost = cfg.get("success_boost", 0.05)
        self._min_time_in_low = timedelta(minutes=cfg.get("min_time_in_low_minutes", 5))
        self._entered_low_at: datetime | None = None

    @staticmethod
    def _load_config() -> dict:
        """Load trust config from trust.yaml, fall back to defaults."""
        from pathlib import Path  # noqa: PLC0415

        config_path = Path("config/trust.yaml")
        if not config_path.exists():
            return {}

        try:
            import yaml  # noqa: PLC0415
        except ImportError as exc:
            logger.warning("Trust config unavailable: PyYAML not installed", error=str(exc))
            return {}

        try:
            data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            logger.warning(
                "Failed to load trust config",
                path=str(config_path),
                error=str(exc),
            )
            return {}

        if not isinstance(data, dict):
            logger.warning(
                "Trust config root is not a mapping",
                path=str(config_path),
            )
            return {}

        trust_cfg = data.get("trust", {})
        thresholds = trust_cfg.get("thresholds", {}) if isinstance(trust_cfg, dict) else {}
        if not isinstance(thresholds, dict):
            logger.warning(
                "Trust config thresholds are not a mapping",
                path=str(config_path),
            )
            return {}
        return thresholds

    # -- public properties --------------------------------------------------

    @property
    def level(self) -> TrustLevel:
        return self._state.level

    @property
    def state(self) -> TrustState:
        return self._state

    # -- evaluation ---------------------------------------------------------

    async def evaluate(self) -> TrustLevel:
        """Re-evaluate and return the current trust level."""
        signals = await self._collect_all_signals()

        # Only override from signal collectors when they actually registered
        # and returned something — preserve manual mutations (record_success, etc.)
        if self._signal_collectors:
            self._state.environment_confidence = signals.get("environment", self._state.environment_confidence)
            self._state.skill_confidence = signals.get("skill", self._state.skill_confidence)
            self._state.execution_confidence = signals.get("execution", self._state.execution_confidence)

        self._apply_decay()

        self._state.composite_score = (
            self._state.environment_confidence * 0.4
            + self._state.skill_confidence * 0.35
            + self._state.execution_confidence * 0.25
        )

        new_level = self._determine_level(self._state.composite_score)

        # Cooldown: don't leave LOW too fast
        if self._state.level == TrustLevel.LOW and new_level != TrustLevel.LOW:
            if self._entered_low_at:
                if (datetime.now(UTC) - self._entered_low_at) < self._min_time_in_low:
                    new_level = TrustLevel.LOW

        if new_level != self._state.level:
            old = self._state.level
            self._state.record_level_change(new_level)
            if new_level == TrustLevel.LOW:
                self._entered_low_at = datetime.now(UTC)
            logger.info(
                "Trust level changed",
                old_level=old.value,
                new_level=new_level.value,
                composite_score=round(self._state.composite_score, 3),
            )
            await self._notify_callbacks(new_level)
            await self._emit_level_change(old, new_level)

        self._state.last_evaluation = datetime.now(UTC)
        return new_level

    # -- recording ----------------------------------------------------------

    async def record_success(self) -> None:
        self._state.consecutive_successes += 1
        self._state.consecutive_failures = 0
        self._state.execution_confidence = min(1.0, self._state.execution_confidence + self._success_boost)
        await self.evaluate()

    async def record_failure(self, severity: str = "medium") -> None:
        self._state.consecutive_failures += 1
        self._state.consecutive_successes = 0
        self._state.last_failure_at = datetime.now(UTC)

        multiplier = {"low": 0.5, "medium": 1.0, "high": 2.0}.get(severity, 1.0)
        penalty = self._failure_penalty * multiplier
        self._state.execution_confidence = max(0.0, self._state.execution_confidence - penalty)

        if self._state.consecutive_failures >= 3:
            self._state.skill_confidence = max(0.0, self._state.skill_confidence - self._failure_penalty)

        await self.evaluate()

    async def adjust_confidence(
        self,
        dimension: str,
        value: float,
        reason: str = "",
    ) -> None:
        """Manually adjust a specific confidence dimension.

        Args:
            dimension: One of 'environment', 'skill', 'execution'
            value: New confidence value (0.0 - 1.0)
            reason: Explanation for the adjustment
        """
        value = max(0.0, min(1.0, value))
        if dimension == "environment":
            self._state.environment_confidence = value
        elif dimension == "skill":
            self._state.skill_confidence = value
        elif dimension == "execution":
            self._state.execution_confidence = value
        else:
            logger.warning("Unknown confidence dimension", dimension=dimension)
            return

        logger.info("Confidence adjusted", dimension=dimension, value=value, reason=reason)
        await self.evaluate()

    async def enter_domain(self, domain: str, familiarity: float = 0.5) -> None:
        self._state.current_domain = domain
        self._state.environment_confidence = familiarity
        await self.evaluate()

    # -- registration -------------------------------------------------------

    def register_signal_collector(self, collector: Callable[[], Awaitable[dict[str, float]]]) -> None:
        self._signal_collectors.append(collector)

    def on_level_change(self, callback: Callable[[TrustLevel], Awaitable[None]]) -> None:
        self._level_callbacks.append(callback)

    # -- constraints --------------------------------------------------------

    def get_constraints(self) -> Any:  # noqa: ANN401
        from aria.core.trust.constraints import get_constraints_for_level  # noqa: PLC0415

        return get_constraints_for_level(self._state.level)

    def should_ask_human(self, action_type: str) -> bool:
        constraints = self.get_constraints()
        return constraints.should_ask_human(action_type)

    # -- internals ----------------------------------------------------------

    def _determine_level(self, score: float) -> TrustLevel:
        if score >= self._high_threshold:
            return TrustLevel.HIGH
        if score <= self._low_threshold:
            return TrustLevel.LOW
        return TrustLevel.MEDIUM

    async def _collect_all_signals(self) -> dict[str, float]:
        signals: dict[str, float] = {"environment": 0.5, "skill": 0.5, "execution": 0.5}
        for collector in self._signal_collectors:
            try:
                collected = await collector()
                signals.update(collected)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Signal collector error", error=str(exc))
        return signals

    def _apply_decay(self) -> None:
        if self._state.last_evaluation:
            hours = (datetime.now(UTC) - self._state.last_evaluation).total_seconds() / 3600
            decay = self._confidence_decay_per_hour * hours
            self._state.environment_confidence = max(0.1, self._state.environment_confidence - decay)
            self._state.skill_confidence = max(0.1, self._state.skill_confidence - decay)
            self._state.execution_confidence = max(0.1, self._state.execution_confidence - decay)

    async def _notify_callbacks(self, new_level: TrustLevel) -> None:
        for cb in self._level_callbacks:
            try:
                await cb(new_level)
            except Exception as exc:  # noqa: BLE001
                logger.error("Level callback error", error=str(exc))

    async def _emit_level_change(self, old: TrustLevel, new: TrustLevel) -> None:
        try:
            from aria.models.events import EventType  # noqa: PLC0415
            from aria.utils.events import EventEmitter  # noqa: PLC0415

            await EventEmitter.emit(
                EventType.AGENT_COMMAND,
                {
                    "type": "trust.level_changed",
                    "old_level": old.value,
                    "new_level": new.value,
                    "composite_score": self._state.composite_score,
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to emit trust event", error=str(exc))


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_trust_envelope: TrustEnvelope | None = None


def get_trust_envelope() -> TrustEnvelope:
    global _trust_envelope  # noqa: PLW0603
    scope = current_task_scope()
    if scope is not None:
        if active_task_scope(scope.session_id) is not scope:
            raise RuntimeError("task_runtime_scope_invalid")
        return scope.service("trust_envelope", TrustEnvelope)
    if _trust_envelope is None:
        _trust_envelope = TrustEnvelope()
    return _trust_envelope
