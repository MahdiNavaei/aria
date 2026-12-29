"""Typed signal models for Phase 54 State Sufficiency Engine."""

from __future__ import annotations

import json
import math
from typing import Any

from pydantic import BaseModel, Field


def clamp01(value: Any, default: float = 0.0) -> float:
    """Clamp numeric values to [0, 1] deterministically."""

    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(v) or math.isinf(v):
        return default
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def canonical_json(value: Any) -> str:
    """Canonical JSON encoding for deterministic fingerprints/serialization."""

    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        return str(value)


class StateSufficiencySignal(BaseModel):
    """A normalized observation signal used in sufficiency evaluation."""

    name: str
    value: Any = None  # noqa: ANN401
    normalized: float | None = Field(default=None, ge=0.0, le=1.0)
    present: bool = True
    source: str = "unknown"
    weight: float = 0.0
    contribution: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_raw(
        cls,
        *,
        name: str,
        value: Any,  # noqa: ANN401
        source: str,
        normalizer: Any | None = None,  # noqa: ANN401
        metadata: dict[str, Any] | None = None,
    ) -> "StateSufficiencySignal":
        """Build a signal and normalize its score."""

        present = value is not None
        if callable(normalizer):
            try:
                normalized = normalizer(value)
            except Exception:  # noqa: BLE001
                normalized = 0.0
        else:
            normalized = _default_normalize(name=name, value=value)
        return cls(
            name=str(name),
            value=value,
            normalized=clamp01(normalized) if normalized is not None else None,
            present=bool(present),
            source=str(source or "unknown"),
            metadata=dict(metadata or {}),
        )


def _default_normalize(*, name: str, value: Any) -> float:
    key = str(name or "").strip().lower()
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if key in {"skeleton_count", "dom_mutation_rate"}:
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 0.0
        if math.isnan(v) or math.isinf(v):
            return 0.0
        # lower is better
        if key == "skeleton_count":
            return 1.0 / (1.0 + max(0.0, v))
        # mutation rate expected in [0..1+] ; lower means stable
        return clamp01(1.0 - min(1.0, max(0.0, v)))
    if key == "network_quiet_window_ms":
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 0.0
        return clamp01(v / 1500.0)
    if key == "observation_age_ms":
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 0.0
        # fresher is better
        return clamp01(1.0 - min(1.0, max(0.0, v) / 5000.0))
    if key in {"result_count", "sheet_count", "entity_count"}:
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 0.0
        return clamp01(min(1.0, max(0.0, v) / 5.0))
    if key == "repeated_capture_consistency":
        return clamp01(value, default=0.0)
    if key == "stdout_stable":
        return 1.0 if bool(value) else 0.0
    if key == "expected_columns_present":
        if isinstance(value, list):
            return 1.0 if len(value) > 0 else 0.0
        return 1.0 if bool(value) else 0.0
    return clamp01(value, default=(1.0 if bool(value) else 0.0))


def deterministic_signal_sort(signals: list[StateSufficiencySignal]) -> list[StateSufficiencySignal]:
    """Stable ordering by name/source for deterministic serialization."""

    return sorted(signals, key=lambda s: (str(s.name), str(s.source), canonical_json(s.metadata)))

