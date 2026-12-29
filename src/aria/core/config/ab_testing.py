"""A/B testing primitives for controlled feature rollout."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class Variant:
    """One experiment variant."""

    name: str
    weight: float = 0.5
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Experiment:
    """A/B test definition."""

    name: str
    variants: list[Variant]
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    ended_at: datetime | None = None

    def normalized_weights(self) -> list[float]:
        """Return normalized variant weights."""
        if not self.variants:
            return []
        total = sum(max(0.0, item.weight) for item in self.variants)
        if total <= 0:
            return [1.0 / len(self.variants)] * len(self.variants)
        return [max(0.0, item.weight) / total for item in self.variants]


class VariantStats(BaseModel):
    """Exposure/conversion stats for one variant."""

    exposures: int = 0
    conversions: int = 0

    @property
    def conversion_rate(self) -> float:
        """Return conversion rate in [0,1]."""
        if self.exposures <= 0:
            return 0.0
        return self.conversions / self.exposures


class ExperimentResult(BaseModel):
    """Human-friendly result payload for one experiment."""

    experiment: str
    started_at: datetime
    ended_at: datetime | None = None
    variants: dict[str, VariantStats] = Field(default_factory=dict)
    winner: str | None = None
    significant: bool = False
    p_value: float | None = None


class ABTestManager:
    """In-process experiment manager with deterministic assignment."""

    def __init__(self) -> None:
        self._experiments: dict[str, Experiment] = {}
        self._stats: dict[str, dict[str, VariantStats]] = {}

    def create_experiment(
        self,
        name: str,
        variants: list[Variant],
    ) -> Experiment:
        """Create or replace an experiment."""
        if len(variants) < 2:
            msg = "Experiment must include at least 2 variants"
            raise ValueError(msg)
        exp = Experiment(name=name, variants=variants)
        self._experiments[name] = exp
        self._stats[name] = {variant.name: VariantStats() for variant in variants}
        logger.info("Experiment created", name=name, variants=[item.name for item in variants])
        return exp

    def get_variant(self, experiment_name: str, subject_id: str) -> str:
        """Deterministically assign one subject to one variant."""
        exp = self._experiments.get(experiment_name)
        if exp is None:
            msg = f"Unknown experiment: {experiment_name}"
            raise ValueError(msg)

        digest = hashlib.sha256(f"{experiment_name}:{subject_id}".encode("utf-8")).hexdigest()
        bucket = (int(digest[:8], 16) % 10_000) / 10_000

        cumulative = 0.0
        weights = exp.normalized_weights()
        for variant, weight in zip(exp.variants, weights):
            cumulative += weight
            if bucket <= cumulative:
                return variant.name
        return exp.variants[-1].name

    def record_exposure(self, experiment_name: str, subject_id: str) -> str:
        """Record exposure and return assigned variant."""
        variant = self.get_variant(experiment_name, subject_id)
        self._stats[experiment_name][variant].exposures += 1
        return variant

    def record_conversion(
        self,
        experiment_name: str,
        subject_id: str,
        *,
        converted: bool = True,
    ) -> str:
        """Record conversion event."""
        variant = self.get_variant(experiment_name, subject_id)
        stat = self._stats[experiment_name][variant]
        stat.exposures += 1
        if converted:
            stat.conversions += 1
        return variant

    def results(self, experiment_name: str) -> ExperimentResult:
        """Return experiment results and significance estimate."""
        exp = self._experiments.get(experiment_name)
        if exp is None:
            msg = f"Unknown experiment: {experiment_name}"
            raise ValueError(msg)

        stats = self._stats.get(experiment_name, {})
        winner = None
        if stats:
            winner = max(stats.items(), key=lambda item: item[1].conversion_rate)[0]

        significant = False
        p_value = None
        if len(stats) == 2:
            names = list(stats.keys())
            first = stats[names[0]]
            second = stats[names[1]]
            p_value = _two_proportion_p_value(
                first.conversions,
                first.exposures,
                second.conversions,
                second.exposures,
            )
            significant = p_value is not None and p_value < 0.05

        return ExperimentResult(
            experiment=experiment_name,
            started_at=exp.started_at,
            ended_at=exp.ended_at,
            variants={name: stat.model_copy(deep=True) for name, stat in stats.items()},
            winner=winner,
            significant=significant,
            p_value=p_value,
        )

    def end_experiment(self, experiment_name: str) -> ExperimentResult:
        """Mark experiment as ended and return final results."""
        exp = self._experiments.get(experiment_name)
        if exp is None:
            msg = f"Unknown experiment: {experiment_name}"
            raise ValueError(msg)
        exp.ended_at = datetime.now(UTC)
        return self.results(experiment_name)


_manager: ABTestManager | None = None


def get_ab_test_manager() -> ABTestManager:
    """Return process-wide A/B manager singleton."""
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = ABTestManager()
    return _manager


def _two_proportion_p_value(
    conversions_a: int,
    total_a: int,
    conversions_b: int,
    total_b: int,
) -> float | None:
    """Return two-sided p-value for a two-proportion z-test."""
    if total_a <= 0 or total_b <= 0:
        return None
    p_a = conversions_a / total_a
    p_b = conversions_b / total_b
    pooled = (conversions_a + conversions_b) / (total_a + total_b)
    variance = pooled * (1 - pooled) * ((1 / total_a) + (1 / total_b))
    if variance <= 0:
        return None
    z_score = (p_a - p_b) / math.sqrt(variance)
    return math.erfc(abs(z_score) / math.sqrt(2))
