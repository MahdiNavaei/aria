"""Adaptive model selection based on quality/latency feedback."""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class CandidateStats:
    """Online stats for one model candidate."""

    model: str
    trials: int = 0
    success_total: float = 0.0
    latency_total_ms: float = 0.0
    quality_total: float = 0.0

    @property
    def success_rate(self) -> float:
        if self.trials <= 0:
            return 0.5
        return self.success_total / self.trials

    @property
    def avg_latency_ms(self) -> float:
        if self.trials <= 0:
            return 1200.0
        return self.latency_total_ms / self.trials

    @property
    def avg_quality(self) -> float:
        if self.trials <= 0:
            return 0.5
        return self.quality_total / self.trials

    def observe(self, *, success: bool, quality: float, latency_ms: int) -> None:
        """Update stats from one outcome."""
        self.trials += 1
        self.success_total += 1.0 if success else 0.0
        self.quality_total += max(0.0, min(1.0, quality))
        self.latency_total_ms += max(1, int(latency_ms))


class AdaptiveModelSelector:
    """Select models using simple UCB-style bandit scoring."""

    def __init__(
        self,
        *,
        enabled: bool,
        state_path: str,
        min_samples: int,
        exploration_rate: float,
        latency_budget_ms: dict[str, int] | None = None,
        rng_seed: int = 42,
    ) -> None:
        self._enabled = enabled
        self._state_path = Path(state_path)
        self._min_samples = max(1, int(min_samples))
        self._exploration_rate = max(0.0, min(1.0, float(exploration_rate)))
        self._latency_budget_ms = {str(k): int(v) for k, v in (latency_budget_ms or {}).items()}
        self._rng = random.Random(rng_seed)
        self._stats: dict[str, CandidateStats] = {}
        self._load()

    @property
    def enabled(self) -> bool:
        return self._enabled

    def select(
        self,
        *,
        candidates: list[str],
        task_type: Any,  # noqa: ANN401
        language: Any,  # noqa: ANN401
    ) -> str:
        """Select best candidate according to online score."""
        if not candidates:
            msg = "Adaptive selector received empty candidate list"
            raise ValueError(msg)
        normalized = [item.strip() for item in candidates if item and item.strip()]
        if not normalized:
            msg = "Adaptive selector received blank candidate list"
            raise ValueError(msg)
        if not self._enabled or len(normalized) == 1:
            return normalized[0]

        task_key = str(getattr(task_type, "value", task_type))
        lang_key = str(getattr(language, "value", language))

        # Occasionally force exploration.
        if self._rng.random() < self._exploration_rate:
            return self._rng.choice(normalized)

        total_trials = sum(
            self._keyed_stats(model, task_key, lang_key).trials for model in normalized
        )
        total_trials = max(total_trials, 1)
        budget = self._latency_budget_ms.get(task_key, self._latency_budget_ms.get("default", 4000))

        best_model = normalized[0]
        best_score = float("-inf")
        for model in normalized:
            stats = self._keyed_stats(model, task_key, lang_key)
            if stats.trials < self._min_samples:
                # Warm-up: prefer under-sampled models early.
                score = 2.0 - (stats.trials / float(self._min_samples))
            else:
                quality = (stats.avg_quality * 0.60) + (stats.success_rate * 0.40)
                latency_penalty = min(stats.avg_latency_ms / max(1, budget), 2.0) * 0.20
                ucb_bonus = math.sqrt((2.0 * math.log(total_trials + 1.0)) / (stats.trials + 1.0))
                score = quality - latency_penalty + (0.10 * ucb_bonus)
            if score > best_score:
                best_score = score
                best_model = model
        return best_model

    def observe(
        self,
        *,
        model: str,
        task_type: Any,  # noqa: ANN401
        language: Any,  # noqa: ANN401
        success: bool,
        latency_ms: int,
        quality: float | None = None,
    ) -> None:
        """Record one model outcome for future routing."""
        normalized = model.strip()
        if not normalized:
            return
        task_key = str(getattr(task_type, "value", task_type))
        lang_key = str(getattr(language, "value", language))
        target = self._keyed_stats(normalized, task_key, lang_key)
        target.observe(
            success=success,
            quality=(quality if quality is not None else (1.0 if success else 0.0)),
            latency_ms=latency_ms,
        )
        self._save()

    def _keyed_stats(self, model: str, task_key: str, lang_key: str) -> CandidateStats:
        key = f"{model}|{task_key}|{lang_key}"
        if key not in self._stats:
            self._stats[key] = CandidateStats(model=model)
        return self._stats[key]

    def _load(self) -> None:
        if not self._state_path.exists():
            return
        try:
            payload = json.loads(self._state_path.read_text(encoding="utf-8"))
            raw = payload.get("stats", {})
            if not isinstance(raw, dict):
                return
            for key, item in raw.items():
                if not isinstance(item, dict):
                    continue
                model = str(item.get("model") or "").strip()
                if not model:
                    continue
                self._stats[key] = CandidateStats(
                    model=model,
                    trials=int(item.get("trials") or 0),
                    success_total=float(item.get("success_total") or 0.0),
                    latency_total_ms=float(item.get("latency_total_ms") or 0.0),
                    quality_total=float(item.get("quality_total") or 0.0),
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load adaptive model selector state", error=str(exc))

    def _save(self) -> None:
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema_version": 1,
                "stats": {
                    key: {
                        "model": value.model,
                        "trials": value.trials,
                        "success_total": value.success_total,
                        "latency_total_ms": value.latency_total_ms,
                        "quality_total": value.quality_total,
                    }
                    for key, value in self._stats.items()
                },
            }
            self._state_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to persist adaptive model selector state", error=str(exc))
