from __future__ import annotations

import hashlib
from typing import Any

from aria.core.observation.observation_bundle_models import ObservationBundle
from aria.core.observation.observation_normalization import canonical_json, normalize_observation_value


def deterministic_fingerprint(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()[:24]


def canonical_bundle_json(bundle: ObservationBundle | dict[str, Any]) -> str:
    payload = bundle.model_dump(mode="json") if hasattr(bundle, "model_dump") else dict(bundle)
    return canonical_json(payload)


def sanitize_compact_summary(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
    if not isinstance(value, dict):
        return None
    out = normalize_observation_value(value, max_list_items=64, max_str_chars=2048, max_depth=8)
    return out if isinstance(out, dict) else None


def parse_bundle_best_effort(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
    if not isinstance(value, dict):
        return None
    normalized = normalize_observation_value(value, max_list_items=128, max_str_chars=2048, max_depth=10)
    return normalized if isinstance(normalized, dict) else None
