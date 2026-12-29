from __future__ import annotations

from typing import Any

from aria.core.observation.observation_bundle_models import ObservationStabilitySummary
from aria.core.observation.observation_normalization import canonical_json, normalize_observation_value
from aria.core.observation.observation_serialization import deterministic_fingerprint


def analyze_capture_stability(
    captures: list[dict[str, Any]] | None,
    *,
    selected_keys: list[str] | None = None,
    stabilization_window_ms: int = 0,
) -> ObservationStabilitySummary:
    cap_list = [dict(x) for x in (captures or []) if isinstance(x, dict)]
    if not cap_list:
        return ObservationStabilitySummary(
            repeated_capture_count=0,
            consistency_score=0.0,
            changed_keys=[],
            stable_keys=[],
            unstable_keys=[],
            stabilization_window_ms=int(stabilization_window_ms),
            convergence_verdict="unknown",
            comparison_fingerprint=deterministic_fingerprint({"captures": 0}),
        )
    keys = selected_keys or sorted({str(k) for c in cap_list for k in c.keys()})
    normalized_caps = [normalize_observation_value(c, max_list_items=16, max_str_chars=256, max_depth=4) for c in cap_list]
    stable_keys: list[str] = []
    changed_keys: list[str] = []
    for key in keys:
        vals = []
        for c in normalized_caps:
            if isinstance(c, dict):
                vals.append(c.get(key))
            else:
                vals.append(None)
        baseline = vals[0] if vals else None
        if all(canonical_json(v) == canonical_json(baseline) for v in vals[1:]):
            stable_keys.append(str(key))
        else:
            changed_keys.append(str(key))
    total_keys = max(1, len(keys))
    score = round(len(stable_keys) / total_keys, 6)
    if len(cap_list) <= 1:
        verdict = "single_capture"
    elif score >= 0.95:
        verdict = "converged"
    elif score >= 0.6:
        verdict = "partially_stable"
    else:
        verdict = "unstable"
    payload = {
        "keys": list(keys),
        "captures": normalized_caps,
        "stability": {"stable": stable_keys, "changed": changed_keys, "score": score},
    }
    return ObservationStabilitySummary(
        repeated_capture_count=len(cap_list),
        consistency_score=score,
        changed_keys=sorted(changed_keys),
        stable_keys=sorted(stable_keys),
        unstable_keys=sorted(changed_keys),
        stabilization_window_ms=int(stabilization_window_ms),
        convergence_verdict=verdict,
        comparison_fingerprint=deterministic_fingerprint(payload),
    )
