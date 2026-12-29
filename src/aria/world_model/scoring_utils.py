"""Deterministic cross-view scoring utilities (Phase 50)."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def aggregate_cross_view_score(
    *,
    local_view_score: float,
    global_view_score: float,
    cross_view_alignment_score: float,
    prediction_confidence_score: float,
    worst_case_outcome_score: float,
    average_prediction_outcome_score: float,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Aggregate cross-view scores with uncertainty-aware weighting (deterministic)."""
    w = {
        "local_view": 0.35,
        "global_view": 0.25,
        "cross_view_alignment": 0.2,
        "worst_case": 0.1,
        "average_outcome": 0.1,
        **{str(k): float(v) for k, v in (weights or {}).items() if _is_number(v)},
    }
    local_score = _clamp01(local_view_score)
    global_score = _clamp01(global_view_score)
    align_score = _clamp01(cross_view_alignment_score)
    conf_score = _clamp01(prediction_confidence_score)
    worst_score = _clamp01(worst_case_outcome_score)
    avg_score = _clamp01(average_prediction_outcome_score)

    confidence_penalty = conf_score
    uncertainty_penalty = 1.0 - conf_score
    final_score = (
        w["local_view"] * local_score
        + w["global_view"] * global_score
        + w["cross_view_alignment"] * (align_score * confidence_penalty)
        + w["worst_case"] * worst_score
        + w["average_outcome"] * avg_score
    ) * (1.0 - 0.25 * uncertainty_penalty)

    result = {
        "local_view_score": round(local_score, 6),
        "global_view_score": round(global_score, 6),
        "cross_view_alignment_score": round(align_score, 6),
        "prediction_confidence_score": round(conf_score, 6),
        "worst_case_outcome_score": round(worst_score, 6),
        "average_prediction_outcome_score": round(avg_score, 6),
        "confidence_penalty": round(confidence_penalty, 6),
        "uncertainty_penalty": round(uncertainty_penalty, 6),
        "final_score": round(_clamp01(final_score), 6),
        "weights": {k: round(float(v), 6) for k, v in w.items()},
    }
    result["score_fingerprint"] = _hash_json(result)
    return result


def degrade_to_local_view(
    score_summary: dict[str, Any] | None,
    *,
    threshold: float,
    reason: str,
) -> dict[str, Any]:
    """Planner fallback: degrade multi-view score to local-view dominant decision."""
    row = dict(score_summary or {})
    local_score = _clamp01(float(row.get("local_view_score") or 0.0))
    row["fallback_applied"] = "degrade_to_local_view"
    row["fallback_reason"] = str(reason or "cross_view_alignment_below_threshold")
    row["fallback_threshold"] = round(_clamp01(threshold), 6)
    row["final_score_before_fallback"] = round(_clamp01(float(row.get("final_score") or 0.0)), 6)
    row["final_score"] = round(local_score, 6)
    row["score_fingerprint"] = _hash_json(row)
    return row


def use_single_view_simulation(
    simulation_result: dict[str, Any] | None,
    *,
    selected_view_id: str,
    threshold: float,
    reason: str,
) -> dict[str, Any]:
    """World-model fallback: downgrade to single-view simulation summary."""
    out = dict(simulation_result or {})
    per_view = dict(out.get("predicted_trajectories_per_view") or {})
    kept = {selected_view_id: per_view.get(selected_view_id)} if selected_view_id in per_view else {}
    out["predicted_trajectories_per_view"] = kept
    out["fallback"] = {
        "applied": True,
        "type": "use_single_view_simulation",
        "selected_view_id": str(selected_view_id or ""),
        "threshold": round(_clamp01(threshold), 6),
        "reason": str(reason or "prediction_confidence_low"),
    }
    out["single_view_mode"] = True
    telemetry = list(out.get("telemetry_events") or [])
    telemetry.append(
        {
            "event_name": "MULTI_VIEW_PREDICTION_COMPLETED",
            "status": "fallback_single_view",
            "selected_view_id": str(selected_view_id or ""),
            "reason": str(reason or "prediction_confidence_low"),
        }
    )
    out["telemetry_events"] = telemetry
    out["result_fingerprint"] = _hash_json(out)
    return out


def rank_cross_view_candidates(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Stable deterministic ranking for planner candidate rows with cross-view scores."""
    ranked = [dict(x) for x in (rows or []) if isinstance(x, dict)]
    ranked.sort(
        key=lambda r: (
            -float(r.get("cross_view_final_score") or r.get("final_score") or 0.0),
            -float(r.get("cross_view_alignment_score") or 0.0),
            -float(r.get("prediction_confidence_score") or 0.0),
            -float(r.get("hierarchical_composite_score") or 0.0),
            int(r.get("cross_view_rank") or r.get("hierarchical_rank") or r.get("rank") or 9999),
            str(r.get("path_id") or r.get("candidate_id") or ""),
        )
    )
    for idx, row in enumerate(ranked, start=1):
        row["cross_view_rank"] = idx
    return ranked


def _clamp01(value: float) -> float:
    if value <= 0.0:
        return 0.0
    if value >= 1.0:
        return 1.0
    return float(value)


def _hash_json(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _is_number(value: Any) -> bool:
    try:
        float(value)
    except Exception:
        return False
    return True

