"""Deterministic adaptive decision policy engine (Phase 48)."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field

from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig

DecisionAction = Literal[
    "commit_current_step",
    "simulate_alternative_path",
    "retry_action_with_exploration",
    "replan",
    "wait_for_human_approval",
    "abort_task",
]


class RankedCandidate(BaseModel):
    """Ranked candidate diagnostics for adaptive decision-making."""

    candidate_id: str
    score: float
    composite_components: dict[str, float] = Field(default_factory=dict)
    semantic_success_likelihood: float = 0.0
    unified_failure_risk: float = 0.0
    structural_drift_risk: float = 0.0
    environment_effect_score: float = 0.0
    observable_effect_confidence: float = 0.0
    observable_state_diff_significance: float = 0.0
    memory_similarity: float = 0.0
    source: str | None = None
    candidate_kind: str = "plan"
    capability: str | None = None
    action_sequence: list[dict[str, Any]] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class RankReport(BaseModel):
    """Deterministic ranking and decision report for adaptive policy."""

    enabled: bool = False
    mode: str = "disabled"
    selected_action: DecisionAction = "commit_current_step"
    selected_candidate_id: str | None = None
    selected_rank: int = 0
    current_candidate_id: str | None = None
    ranked_candidates: list[RankedCandidate] = Field(default_factory=list)
    top_score: float = 0.0
    current_score: float = 0.0
    score_delta_vs_current: float = 0.0
    thresholds_triggered: list[str] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)
    report_fingerprint: str | None = None


def evaluate_plan_candidates(
    plan_candidates: list[dict[str, Any]] | None,
    predictive_data: dict[str, Any] | None,
    history: dict[str, Any] | list[dict[str, Any]] | None,
    config: AdaptivePlanningConfig,
) -> RankReport:
    """Rank candidates using deterministic weighted combination and choose an action."""
    if not config.enabled or config.mode == "disabled":
        report = RankReport(enabled=False, mode="disabled")
        report.report_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"report_fingerprint"}))
        return report

    candidates = [dict(x) for x in list(plan_candidates or []) if isinstance(x, dict)]
    predictive_lookup = _predictive_lookup(predictive_data)
    history_stats = _history_stats(history)
    ranked: list[RankedCandidate] = []
    current_id: str | None = None

    for idx, candidate in enumerate(candidates):
        cid = str(candidate.get("candidate_id") or f"candidate_{idx}")
        if idx == 0 and current_id is None:
            current_id = cid
        if bool(candidate.get("is_current")):
            current_id = cid
        pred = dict(predictive_lookup.get(cid) or {})
        signal = _compute_candidate_signals(candidate, pred, history_stats)
        components, score = _composite_score(signal, config)
        ranked.append(
            RankedCandidate(
                candidate_id=cid,
                score=round(score, 6),
                composite_components={k: round(v, 6) for k, v in components.items()},
                semantic_success_likelihood=round(signal["semantic_success_likelihood"], 6),
                unified_failure_risk=round(signal["unified_failure_risk"], 6),
                structural_drift_risk=round(signal["structural_drift_risk"], 6),
                environment_effect_score=round(signal["environment_effect_score"], 6),
                observable_effect_confidence=round(signal["observable_effect_confidence"], 6),
                observable_state_diff_significance=round(signal["observable_state_diff_significance"], 6),
                memory_similarity=round(signal["memory_similarity"], 6),
                source=str(candidate.get("source") or ""),
                candidate_kind=str(candidate.get("candidate_kind") or "plan"),
                capability=str(candidate.get("capability") or "") or None,
                action_sequence=[dict(x) for x in list(candidate.get("action_sequence") or []) if isinstance(x, dict)],
                diagnostics={
                    "predictive_source": str(pred.get("source") or "none"),
                    "history_matches": int(signal.get("_history_match_count") or 0),
                },
            )
        )

    ranked.sort(
        key=lambda row: (
            -float(row.score),
            -float(row.semantic_success_likelihood),
            float(row.unified_failure_risk),
            str(row.candidate_id),
        )
    )

    current_ranked = next((r for r in ranked if r.candidate_id == current_id), ranked[0] if ranked else None)
    best = ranked[0] if ranked else None
    action: DecisionAction = "commit_current_step"
    thresholds_triggered: list[str] = []

    if best is not None:
        if best.unified_failure_risk >= config.thresholds.abort_risk:
            action = "abort_task"
            thresholds_triggered.append("abort_risk")
        elif best.unified_failure_risk >= config.thresholds.wait_human_risk:
            action = "wait_for_human_approval"
            thresholds_triggered.append("wait_human_risk")
        elif best.unified_failure_risk >= config.thresholds.replan_risk:
            action = "replan"
            thresholds_triggered.append("replan_risk")
        elif best.unified_failure_risk >= config.thresholds.exploration_retry_risk_min:
            action = "retry_action_with_exploration"
            thresholds_triggered.append("exploration_retry_risk")

        if current_ranked is not None and best.candidate_id != current_ranked.candidate_id:
            delta = float(best.score) - float(current_ranked.score)
            if delta >= float(config.thresholds.alternate_path_min_score_delta):
                action = "simulate_alternative_path"
                thresholds_triggered.append("alternate_path_delta")

    report = RankReport(
        enabled=True,
        mode=config.mode,
        selected_action=action,
        selected_candidate_id=(best.candidate_id if best else None),
        selected_rank=(1 if best else 0),
        current_candidate_id=current_id,
        ranked_candidates=ranked,
        top_score=(float(best.score) if best else 0.0),
        current_score=(float(current_ranked.score) if current_ranked else 0.0),
        score_delta_vs_current=((float(best.score) - float(current_ranked.score)) if best and current_ranked else 0.0),
        thresholds_triggered=thresholds_triggered,
        diagnostics={
            "weights": config.weights.model_dump(mode="json"),
            "thresholds": config.thresholds.model_dump(mode="json"),
            "candidate_count": len(ranked),
            "history_stats": history_stats,
        },
    )
    report.report_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"report_fingerprint"}))
    return report


def _predictive_lookup(predictive_data: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    if not isinstance(predictive_data, dict):
        return lookup
    rows = predictive_data.get("candidate_predictions")
    if not isinstance(rows, list):
        return lookup
    for row in rows:
        if not isinstance(row, dict):
            continue
        cid = str(row.get("candidate_id") or "").strip()
        if not cid:
            continue
        lookup[cid] = dict(row)
    return lookup


def _history_stats(history: dict[str, Any] | list[dict[str, Any]] | None) -> dict[str, Any]:
    if isinstance(history, dict):
        transitions = history.get("transitions")
        if isinstance(transitions, list):
            rows = [dict(x) for x in transitions if isinstance(x, dict)]
        else:
            rows = []
    elif isinstance(history, list):
        rows = [dict(x) for x in history if isinstance(x, dict)]
    else:
        rows = []
    capability_counts: dict[str, int] = {}
    failure_counts: dict[str, int] = {}
    success_counts: dict[str, int] = {}
    for row in rows:
        action = row.get("action") if isinstance(row.get("action"), dict) else {}
        cap = str(action.get("capability") or "unknown")
        capability_counts[cap] = capability_counts.get(cap, 0) + 1
        if bool(row.get("semantic_success")):
            success_counts[cap] = success_counts.get(cap, 0) + 1
        else:
            failure_counts[cap] = failure_counts.get(cap, 0) + 1
    return {
        "transition_count": len(rows),
        "capability_counts": dict(sorted(capability_counts.items())),
        "success_counts": dict(sorted(success_counts.items())),
        "failure_counts": dict(sorted(failure_counts.items())),
    }


def _compute_candidate_signals(candidate: dict[str, Any], pred: dict[str, Any], history_stats: dict[str, Any]) -> dict[str, float]:
    semantic_success = _clamp01(pred.get("semantic_success_likelihood"))
    unified_failure_risk = _clamp01(pred.get("unified_failure_risk", pred.get("failure_risk")))
    structural_drift_risk = _clamp01(pred.get("structural_drift_risk"))
    environment_effect_score = _clamp01(pred.get("environment_effect_score", pred.get("effect_score")))
    observable_effect_confidence = _clamp01(pred.get("observable_effect_confidence", environment_effect_score))
    observable_state_diff_significance = _clamp01(pred.get("observable_state_diff_significance", structural_drift_risk))

    capability = str(candidate.get("capability") or "")
    history_cap_counts = history_stats.get("capability_counts") if isinstance(history_stats, dict) else {}
    history_success_counts = history_stats.get("success_counts") if isinstance(history_stats, dict) else {}
    history_fail_counts = history_stats.get("failure_counts") if isinstance(history_stats, dict) else {}
    total_matches = int(history_cap_counts.get(capability, 0)) if isinstance(history_cap_counts, dict) else 0
    success_matches = int(history_success_counts.get(capability, 0)) if isinstance(history_success_counts, dict) else 0
    fail_matches = int(history_fail_counts.get(capability, 0)) if isinstance(history_fail_counts, dict) else 0
    memory_similarity = 0.0
    if total_matches > 0:
        memory_similarity = _clamp01(success_matches / max(1, total_matches))
        unified_failure_risk = _clamp01(max(unified_failure_risk, fail_matches / max(1, total_matches)))

    return {
        "semantic_success_likelihood": semantic_success,
        "unified_failure_risk": unified_failure_risk,
        "structural_drift_risk": structural_drift_risk,
        "environment_effect_score": environment_effect_score,
        "observable_effect_confidence": observable_effect_confidence,
        "observable_state_diff_significance": observable_state_diff_significance,
        "memory_similarity": memory_similarity,
        "_history_match_count": float(total_matches),
    }


def _composite_score(signal: dict[str, float], config: AdaptivePlanningConfig) -> tuple[dict[str, float], float]:
    w = config.weights
    drift_stability = _clamp01(1.0 - signal["structural_drift_risk"])
    observable_stability = _clamp01(1.0 - signal["observable_state_diff_significance"])
    failure_safety = _clamp01(1.0 - signal["unified_failure_risk"])
    components = {
        "semantic_success": float(w.semantic_success) * signal["semantic_success_likelihood"],
        "failure_safety": float(w.unified_failure_risk) * failure_safety,
        "predicted_effect_value": float(w.predicted_effect_value) * signal["environment_effect_score"],
        "structural_drift_stability": float(w.structural_drift_stability) * drift_stability,
        "observable_effect_confidence": float(w.observable_effect_confidence) * signal["observable_effect_confidence"],
        "observable_state_diff_stability": float(w.observable_state_diff_significance) * observable_stability,
        "memory_similarity": float(w.memory_similarity) * signal["memory_similarity"],
    }
    score = sum(components.values())
    return components, score


def _clamp01(value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _fingerprint(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
