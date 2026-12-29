"""Deterministic advisory world model learner (Phase 47, additive only)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from aria.core.schemas.execution import (
    PredictedTrajectory,
    StateDiffReport,
    StateSnapshot,
    WorldModelSummary,
)


@dataclass
class _TransitionStats:
    key: str
    domain: str
    action_capability: str
    count: int = 0
    next_state_counts: dict[str, int] = field(default_factory=dict)
    diff_type_counts: dict[str, int] = field(default_factory=dict)
    semantic_success_count: int = 0
    external_failure_count: int = 0
    drift_significance_sum: float = 0.0
    effect_count: int = 0
    prediction_similarity_sum: float = 0.0
    prediction_similarity_last: float = 0.0


class WorldModelLearner:
    """Deterministic transition-frequency world model over observable state summaries."""

    MODEL_VERSION = "phase47.world_model.v1"

    def __init__(self) -> None:
        self.transition_function: dict[str, _TransitionStats] = {}
        self._summary = WorldModelSummary(model_version=self.MODEL_VERSION)

    def update_model(self, history: list[dict[str, Any]] | dict[str, Any] | None) -> WorldModelSummary:
        """Rebuild transition function from world memory transitions (deterministic)."""
        transitions = _extract_transitions(history)
        self.transition_function = {}
        transition_count = 0
        domain_counts: dict[str, int] = {}
        action_patterns: set[str] = set()
        similarity_values: list[float] = []
        for row in transitions:
            transition_count += 1
            pre = _state_dict(row.get("pre_state"))
            post = _state_dict(row.get("post_state"))
            action = _action_dict(row.get("action"))
            diff = _diff_dict(row.get("state_diff_report"))
            key = _latent_transition_key(pre, action)
            domain = _domain_of(pre, post)
            action_capability = str(action.get("capability") or "unknown")
            stats = self.transition_function.get(key)
            if stats is None:
                stats = _TransitionStats(key=key, domain=domain, action_capability=action_capability)
                self.transition_function[key] = stats
            stats.count += 1
            post_sig = _state_signature(post) or "unknown"
            stats.next_state_counts[post_sig] = stats.next_state_counts.get(post_sig, 0) + 1
            diff_type = str(diff.get("diff_type") or "generic")
            stats.diff_type_counts[diff_type] = stats.diff_type_counts.get(diff_type, 0) + 1
            if bool(row.get("semantic_success")):
                stats.semantic_success_count += 1
            unified_failure = str(row.get("unified_failure_type") or "none")
            if unified_failure not in {"none", ""}:
                stats.external_failure_count += 1
            try:
                stats.drift_significance_sum += float((_diff_dict(row.get("drift_report"))).get("significance_score") or 0.0)
            except (TypeError, ValueError):
                pass
            if bool(diff.get("effect_occurred")):
                stats.effect_count += 1
            predicted = self.predict_next_state(pre, action)
            sim = _prediction_similarity(predicted, post, diff)
            stats.prediction_similarity_sum += sim
            stats.prediction_similarity_last = sim
            similarity_values.append(sim)
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
            action_patterns.add(f"{domain}:{action_capability}")

        mean_sim = (sum(similarity_values) / len(similarity_values)) if similarity_values else 0.0
        recent_sim = similarity_values[-1] if similarity_values else 0.0
        summary = WorldModelSummary(
            model_version=self.MODEL_VERSION,
            transition_count=transition_count,
            domain_transition_counts=dict(sorted(domain_counts.items())),
            action_pattern_count=len(action_patterns),
            mean_prediction_similarity=round(_clamp01(mean_sim), 6),
            recent_prediction_similarity=round(_clamp01(recent_sim), 6),
            memory_retrieval_count=0,
            notes=[
                "deterministic_transition_frequency_model",
                "advisory_only_no_runtime_policy_change",
            ],
        )
        summary.update_fingerprint = _hash_json(
            {
                "transition_count": summary.transition_count,
                "domain_counts": summary.domain_transition_counts,
                "action_patterns": sorted(action_patterns),
                "mean_similarity": summary.mean_prediction_similarity,
                "recent_similarity": summary.recent_prediction_similarity,
                "transition_keys": sorted(self.transition_function.keys()),
            }
        )
        self._summary = summary
        return summary

    def predict_next_state(
        self,
        current_state: StateSnapshot | dict[str, Any] | None,
        action: dict[str, Any] | str | None,
    ) -> dict[str, Any]:
        """Predict next-state summary from current state + action using learned transition stats."""
        state = _state_dict(current_state)
        action_dict = _action_dict(action)
        key = _latent_transition_key(state, action_dict)
        stats = self.transition_function.get(key)
        if stats is None:
            return {
                "domain": _domain_of(state, None),
                "predicted_state_signature": _state_signature(state),
                "predicted_diff_type": "generic",
                "semantic_success_likelihood": 0.5,
                "failure_risk": 0.5,
                "structural_drift_risk": 0.5,
                "effect_score": 0.5,
                "confidence": 0.0,
                "latent_key": key,
            }
        dominant_next, dominant_count = _dominant(stats.next_state_counts)
        dominant_diff, _ = _dominant(stats.diff_type_counts)
        total = max(1, stats.count)
        semantic_likelihood = stats.semantic_success_count / total
        failure_risk = stats.external_failure_count / total
        effect_score = stats.effect_count / total
        drift_risk = (stats.drift_significance_sum / total)
        confidence = min(1.0, stats.count / 8.0)
        return {
            "domain": stats.domain,
            "predicted_state_signature": dominant_next,
            "predicted_diff_type": dominant_diff,
            "semantic_success_likelihood": round(_clamp01(semantic_likelihood), 6),
            "failure_risk": round(_clamp01(failure_risk), 6),
            "structural_drift_risk": round(_clamp01(drift_risk), 6),
            "effect_score": round(_clamp01(effect_score), 6),
            "confidence": round(_clamp01(confidence), 6),
            "latent_key": key,
        }

    def simulate_trajectory(
        self,
        initial_state: StateSnapshot | dict[str, Any] | None,
        action_sequence: list[dict[str, Any] | str] | None,
    ) -> PredictedTrajectory:
        """Imagine a rollout by iteratively applying predict_next_state (pure, no side effects)."""
        actions = list(action_sequence or [])
        current = _state_dict(initial_state)
        predicted_states: list[dict[str, Any]] = []
        predicted_diffs: list[dict[str, Any]] = []
        sem_scores: list[float] = []
        fail_risks: list[float] = []
        effect_scores: list[float] = []
        for raw_action in actions:
            action = _action_dict(raw_action)
            pred = self.predict_next_state(current, action)
            sem_scores.append(float(pred.get("semantic_success_likelihood") or 0.0))
            fail_risks.append(float(pred.get("failure_risk") or 0.0))
            effect_scores.append(float(pred.get("effect_score") or 0.0))
            predicted_states.append(
                {
                    "domain": pred.get("domain"),
                    "predicted_state_signature": pred.get("predicted_state_signature"),
                    "confidence": pred.get("confidence"),
                    "latent_key": pred.get("latent_key"),
                }
            )
            predicted_diffs.append(
                {
                    "diff_type": pred.get("predicted_diff_type"),
                    "failure_risk": pred.get("failure_risk"),
                    "structural_drift_risk": pred.get("structural_drift_risk"),
                    "effect_score": pred.get("effect_score"),
                }
            )
            current = {
                "domain": pred.get("domain"),
                "state_fingerprint": pred.get("predicted_state_signature"),
                "primary_signature": pred.get("predicted_state_signature"),
                "metadata": {"latent_key": pred.get("latent_key")},
            }
        trajectory = PredictedTrajectory(
            horizon=len(actions),
            initial_state_signature=_state_signature(_state_dict(initial_state)),
            predicted_states=predicted_states,
            predicted_diffs=predicted_diffs,
            predicted_semantic_success_likelihood=round(_mean(sem_scores), 6),
            predicted_failure_risk=round(_mean(fail_risks), 6),
            predicted_effect_score=round(_mean(effect_scores), 6),
        )
        trajectory.trajectory_fingerprint = _hash_json(
            trajectory.model_dump(mode="json", exclude={"trajectory_fingerprint"})
        )
        return trajectory

    def summary(self) -> WorldModelSummary:
        """Return last computed world model summary."""
        return self._summary.model_copy(deep=True)


def _extract_transitions(history: list[dict[str, Any]] | dict[str, Any] | None) -> list[dict[str, Any]]:
    if isinstance(history, dict):
        raw = history.get("transitions")
        if isinstance(raw, list):
            return [dict(x) for x in raw if isinstance(x, dict)]
        return []
    if isinstance(history, list):
        return [dict(x) for x in history if isinstance(x, dict)]
    return []


def _state_dict(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else None
        except Exception:
            return None
    if isinstance(value, dict):
        return dict(value)
    return None


def _action_dict(value: dict[str, Any] | str | None) -> dict[str, Any]:
    if isinstance(value, str):
        return {"kind": "capability", "capability": value}
    if isinstance(value, dict):
        params_fp = str(value.get("parameters_fingerprint") or "")
        if not params_fp and isinstance(value.get("parameters"), dict):
            try:
                params_raw = json.dumps(value.get("parameters"), sort_keys=True, ensure_ascii=False, default=str)
            except Exception:
                params_raw = str(value.get("parameters"))
            params_fp = hashlib.sha256(params_raw.encode("utf-8")).hexdigest()[:16]
        return {
            "kind": str(value.get("kind") or "capability"),
            "capability": str(value.get("capability") or value.get("action") or "unknown"),
            "parameters_fingerprint": params_fp,
            "intent": str(value.get("intent") or ""),
        }
    return {"kind": "unknown", "capability": "unknown"}


def _diff_dict(value: StateDiffReport | dict[str, Any] | None) -> dict[str, Any]:
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _latent_transition_key(state: dict[str, Any] | None, action: dict[str, Any]) -> str:
    payload = {
        "domain": _domain_of(state, None),
        "state_signature": _state_signature(state),
        "affordance_signature": (state or {}).get("affordance_signature") if isinstance(state, dict) else None,
        "action_kind": action.get("kind"),
        "action_capability": action.get("capability"),
        "action_params": action.get("parameters_fingerprint"),
    }
    return _hash_json(payload)


def _domain_of(pre_state: dict[str, Any] | None, post_state: dict[str, Any] | None) -> str:
    for row in (pre_state, post_state):
        if isinstance(row, dict):
            domain = str(row.get("domain") or "").strip().lower()
            if domain:
                return domain
    return "unknown"


def _state_signature(state: dict[str, Any] | None) -> str | None:
    if not isinstance(state, dict):
        return None
    return str(
        state.get("state_fingerprint")
        or state.get("primary_signature")
        or state.get("visible_content_hash")
        or ""
    ) or None


def _dominant(counts: dict[str, int]) -> tuple[str | None, int]:
    if not counts:
        return None, 0
    key = sorted(counts.items(), key=lambda kv: (-int(kv[1]), str(kv[0])))[0]
    return key[0], int(key[1])


def _prediction_similarity(prediction: dict[str, Any], actual_post_state: dict[str, Any] | None, actual_diff: dict[str, Any]) -> float:
    if not isinstance(actual_post_state, dict):
        return 0.0
    score = 0.0
    if str(prediction.get("predicted_state_signature") or "") == str(_state_signature(actual_post_state) or ""):
        score += 0.5
    if str(prediction.get("predicted_diff_type") or "") == str(actual_diff.get("diff_type") or ""):
        score += 0.2
    pred_effect = float(prediction.get("effect_score") or 0.0)
    actual_effect = 1.0 if bool(actual_diff.get("effect_occurred")) else 0.0
    score += max(0.0, 0.15 - abs(pred_effect - actual_effect) * 0.15)
    pred_fail = float(prediction.get("failure_risk") or 0.0)
    actual_fail = 0.0 if str(actual_diff.get("domain_hint") or "") else 0.0
    score += max(0.0, 0.15 - abs(pred_fail - actual_fail) * 0.15)
    return _clamp01(score)


def _mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _clamp01(value: float) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _hash_json(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
