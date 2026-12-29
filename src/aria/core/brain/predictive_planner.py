"""Deterministic predictive planning advisory layer (Phase 47, additive only)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.brain.world_model import WorldModelLearner
from aria.core.schemas.execution import ActionSequenceScore, PredictedTrajectory, StateSnapshot


def generate_candidate_action_sequences(
    current_state: StateSnapshot | dict[str, Any] | None,
    horizon: int,
    *,
    planned_steps: list[Any] | None = None,  # noqa: ANN401
    max_candidates: int = 6,
) -> list[list[dict[str, Any]]]:
    """Generate deterministic candidate action sequences (advisory only)."""
    _ = current_state
    h = max(1, int(horizon))
    candidates: list[list[dict[str, Any]]] = []
    normalized_steps = [_step_to_action(step) for step in list(planned_steps or []) if _step_to_action(step)]
    if normalized_steps:
        primary = normalized_steps[:h]
        if primary:
            candidates.append(primary)
        for prefix_len in range(1, min(h, len(normalized_steps))):
            candidates.append(primary[:prefix_len])
        if len(primary) >= 2:
            rotated = primary[1:2] + primary[0:1] + primary[2:]
            if rotated != primary:
                candidates.append(rotated)
        if len(primary) >= 2:
            last_first = primary[-1:] + primary[:-1]
            if last_first != primary:
                candidates.append(last_first)
    else:
        # Minimal domain-agnostic fallback when no plan exists; still deterministic.
        candidates = [
            [{"capability": "web.wait", "parameters": {"seconds": 1}, "kind": "capability"}][:h],
            [{"capability": "web.extract", "parameters": {}, "kind": "capability"}][:h],
        ]
    deduped: list[list[dict[str, Any]]] = []
    seen: set[str] = set()
    for seq in candidates:
        if not seq:
            continue
        fp = _fingerprint(seq)
        if fp in seen:
            continue
        seen.add(fp)
        deduped.append(seq)
        if len(deduped) >= max(1, int(max_candidates)):
            break
    return deduped


def simulate_in_world_model(
    state: StateSnapshot | dict[str, Any] | None,
    sequences: list[list[dict[str, Any]]],
    *,
    world_model: WorldModelLearner,
) -> list[PredictedTrajectory]:
    """Simulate candidate sequences in world model (pure, no side effects)."""
    outputs: list[PredictedTrajectory] = []
    for seq in sequences:
        outputs.append(world_model.simulate_trajectory(state, seq))
    return outputs


def score_predicted_outcomes(
    predictions: list[PredictedTrajectory],
    heuristics: dict[str, float] | None = None,
    *,
    sequences: list[list[dict[str, Any]]] | None = None,
) -> list[ActionSequenceScore]:
    """Score predicted trajectories deterministically with bounded heuristic weights."""
    weights = _normalize_weights(heuristics)
    seqs = list(sequences or [[] for _ in predictions])
    scored: list[ActionSequenceScore] = []
    for idx, pred in enumerate(predictions):
        seq = seqs[idx] if idx < len(seqs) else []
        semantic = _clamp01(pred.predicted_semantic_success_likelihood)
        failure_risk = _clamp01(pred.predicted_failure_risk)
        drift_risk = _clamp01(_avg([float((d or {}).get("structural_drift_risk") or 0.0) for d in pred.predicted_diffs]))
        effect_score = _clamp01(pred.predicted_effect_score)
        composite = (
            (weights["semantic_success"] * semantic)
            - (weights["failure_risk"] * failure_risk)
            - (weights["drift_risk"] * drift_risk)
            + (weights["effect_score"] * effect_score)
        )
        scored.append(
            ActionSequenceScore(
                action_sequence=[dict(x) for x in seq if isinstance(x, dict)],
                horizon=int(pred.horizon or len(seq)),
                score=round(composite, 6),
                semantic_success_likelihood=round(semantic, 6),
                unified_failure_risk=round(failure_risk, 6),
                structural_drift_risk=round(drift_risk, 6),
                environment_effect_score=round(effect_score, 6),
                predicted_trajectory=pred,
                rationale=(
                    f"semantic={semantic:.3f}, failure_risk={failure_risk:.3f}, "
                    f"drift_risk={drift_risk:.3f}, effect={effect_score:.3f}"
                ),
            )
        )
    scored.sort(
        key=lambda row: (
            -float(row.score),
            -float(row.semantic_success_likelihood),
            float(row.unified_failure_risk),
            _fingerprint(row.action_sequence),
        )
    )
    return scored


def _step_to_action(step: Any) -> dict[str, Any] | None:  # noqa: ANN401
    capability = str(getattr(step, "capability", "") or (step.get("capability") if isinstance(step, dict) else ""))
    if not capability:
        return None
    if isinstance(step, dict):
        params = dict(step.get("parameters") or {})
        action_label = str(step.get("action") or "")
    else:
        params = dict(getattr(step, "parameters", {}) or {})
        action_label = str(getattr(step, "action", "") or "")
    return {
        "kind": "capability",
        "capability": capability,
        "parameters": params,
        "intent": action_label[:120] or None,
    }


def _normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    base = {
        "semantic_success": 1.0,
        "failure_risk": 0.8,
        "drift_risk": 0.5,
        "effect_score": 0.4,
    }
    if not isinstance(weights, dict):
        return base
    for key in list(base):
        value = weights.get(key)
        try:
            if value is not None:
                base[key] = max(0.0, min(2.0, float(value)))
        except (TypeError, ValueError):
            continue
    return base


def _avg(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _clamp01(value: float) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.0
    return 0.0 if value < 0.0 else 1.0 if value > 1.0 else value


def _fingerprint(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
