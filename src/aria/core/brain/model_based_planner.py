"""Model-based planner coordination layer (Phase 48, additive with optional active selection)."""

from __future__ import annotations

from typing import Any

from aria.core.brain.adaptive_decision_policy import RankReport, evaluate_plan_candidates
from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig
from aria.core.brain.predictive_planner import (
    generate_candidate_action_sequences,
    score_predicted_outcomes,
    simulate_in_world_model,
)
from aria.core.brain.world_memory import query_similar_histories, recent_transitions
from aria.core.brain.world_model import WorldModelLearner
from aria.core.brain.state import Plan, Step


def simulate_and_score(
    action_seq: list[dict[str, Any]],
    world_model: WorldModelLearner,
    config: AdaptivePlanningConfig,
    *,
    current_state: dict[str, Any] | Any | None = None,  # noqa: ANN401
) -> dict[str, Any]:
    """Simulate and score a single candidate sequence in the world model."""
    trajectory = world_model.simulate_trajectory(current_state, action_seq[: max(1, int(config.simulation_horizon))])
    scores = score_predicted_outcomes([trajectory], None, sequences=[action_seq])
    top = scores[0] if scores else None
    return {
        "trajectory": trajectory.model_dump(mode="json"),
        "score": top.model_dump(mode="json") if top is not None else None,
    }


def generate_and_rank_plans(
    planner_output: Plan,
    world_model_data: dict[str, Any] | None,
    config: AdaptivePlanningConfig,
) -> dict[str, Any]:
    """Generate plan alternatives, simulate them, and rank deterministically."""
    plan = planner_output
    if not config.enabled or config.mode == "disabled":
        return {
            "enabled": False,
            "selected_plan": plan,
            "rank_report": RankReport(enabled=False, mode="disabled").model_dump(mode="json"),
            "ranked_plan_list": [],
            "rank_scores": [],
            "simulation_trace_summaries": [],
        }

    wm_data = dict(world_model_data or {})
    current_state = wm_data.get("current_state")
    world_memory = wm_data.get("world_memory")
    learner = WorldModelLearner()
    summary = learner.update_model(recent_transitions(world_memory, limit=96))

    sequences = generate_candidate_action_sequences(
        current_state,
        horizon=int(config.simulation_horizon),
        planned_steps=_remaining_steps(plan, max_steps=max(1, int(config.simulation_horizon))),
        max_candidates=int(config.max_plan_alternatives),
    )
    candidate_plans = _build_candidate_plans(plan, sequences, limit=int(config.max_plan_alternatives))
    predictive_rows: list[dict[str, Any]] = []
    for row in candidate_plans:
        trajectory = learner.simulate_trajectory(current_state, row["action_sequence"])
        scored = score_predicted_outcomes([trajectory], None, sequences=[row["action_sequence"]])
        top_score = scored[0] if scored else None
        predictive_rows.append(
            {
                "candidate_id": row["candidate_id"],
                "source": "world_model_simulation",
                "semantic_success_likelihood": float(
                    (top_score.semantic_success_likelihood if top_score is not None else trajectory.predicted_semantic_success_likelihood)
                    or 0.0
                ),
                "unified_failure_risk": float(
                    (top_score.unified_failure_risk if top_score is not None else trajectory.predicted_failure_risk) or 0.0
                ),
                "structural_drift_risk": float((top_score.structural_drift_risk if top_score is not None else 0.0) or 0.0),
                "environment_effect_score": float(
                    (top_score.environment_effect_score if top_score is not None else trajectory.predicted_effect_score) or 0.0
                ),
                "observable_effect_confidence": float(trajectory.predicted_effect_score or 0.0),
                "observable_state_diff_significance": float(
                    _avg([float((d or {}).get("structural_drift_risk") or 0.0) for d in trajectory.predicted_diffs])
                ),
                "simulation_trace_summary": {
                    "trajectory_fingerprint": trajectory.trajectory_fingerprint,
                    "horizon": trajectory.horizon,
                    "predicted_failure_risk": trajectory.predicted_failure_risk,
                    "predicted_semantic_success_likelihood": trajectory.predicted_semantic_success_likelihood,
                },
                "raw_score": top_score.model_dump(mode="json") if top_score is not None else None,
            }
        )

    history = world_memory if isinstance(world_memory, (dict, list)) else {}
    rank_report = evaluate_plan_candidates(
        candidate_plans,
        {"candidate_predictions": predictive_rows},
        history,
        config,
    )
    chosen = _select_plan_by_rank(plan, candidate_plans, rank_report, config)

    similar = query_similar_histories(
        world_memory if isinstance(world_memory, dict) else {},
        {
            **(_model_dump(current_state) if current_state is not None else {}),
            "action": candidate_plans[0]["action_sequence"][0] if candidate_plans and candidate_plans[0]["action_sequence"] else None,
        },
        max_items=5,
    )
    summary.memory_retrieval_count = len(similar)
    rank_diag = rank_report.model_dump(mode="json")
    rank_diag["world_model_summary"] = summary.model_dump(mode="json")

    return {
        "enabled": True,
        "selected_plan": chosen,
        "rank_report": rank_diag,
        "ranked_plan_list": [
            {
                "candidate_id": r.candidate_id,
                "score": r.score,
                "capability": r.capability,
                "candidate_kind": r.candidate_kind,
                "action_sequence": r.action_sequence,
            }
            for r in rank_report.ranked_candidates[: max(1, int(config.top_n_candidates))]
        ],
        "rank_scores": [
            {
                "candidate_id": r.candidate_id,
                "score": r.score,
                "components": r.composite_components,
            }
            for r in rank_report.ranked_candidates[: max(1, int(config.top_n_candidates))]
        ],
        "simulation_trace_summaries": [
            {
                "candidate_id": row["candidate_id"],
                "source": row.get("source"),
                "simulation_trace_summary": row.get("simulation_trace_summary"),
            }
            for row in predictive_rows[: max(1, int(config.top_n_candidates))]
        ],
        "candidate_predictions": predictive_rows,
        "retrieved_similar_histories": similar,
    }


def _remaining_steps(plan: Plan, *, max_steps: int) -> list[Step]:
    idx = int(plan.current_step_index or 0)
    return list(plan.steps[idx : idx + max(1, int(max_steps))])


def _build_candidate_plans(plan: Plan, sequences: list[list[dict[str, Any]]], *, limit: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    base_steps = _remaining_steps(plan, max_steps=max(1, int(limit)))
    # Candidate 0 = current plan prefix
    out.append(
        {
            "candidate_id": "candidate_current",
            "is_current": True,
            "source": "planner_current",
            "candidate_kind": "plan",
            "capability": str(base_steps[0].capability if base_steps else ""),
            "action_sequence": [_step_to_action(s) for s in base_steps],
            "plan_variant": plan.model_copy(deep=True),
        }
    )
    for idx, seq in enumerate(sequences):
        if not seq:
            continue
        variant = _apply_sequence_to_plan(plan, seq)
        out.append(
            {
                "candidate_id": f"candidate_seq_{idx+1}",
                "is_current": False,
                "source": "world_model_candidate",
                "candidate_kind": "plan",
                "capability": str(seq[0].get("capability") or ""),
                "action_sequence": [dict(x) for x in seq],
                "plan_variant": variant,
            }
        )
        if len(out) >= max(2, int(limit)):
            break
    # Deduplicate by action sequence fingerprint, preserving current candidate first.
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for row in out:
        fp = _fingerprint(row.get("action_sequence") or [])
        if fp in seen and not bool(row.get("is_current")):
            continue
        seen.add(fp)
        deduped.append(row)
    return deduped


def _apply_sequence_to_plan(plan: Plan, sequence: list[dict[str, Any]]) -> Plan:
    variant = plan.model_copy(deep=True)
    idx = int(variant.current_step_index or 0)
    for offset, action in enumerate(sequence):
        pos = idx + offset
        if pos >= len(variant.steps):
            break
        step = variant.steps[pos]
        step.capability = str(action.get("capability") or step.capability)
        params = action.get("parameters")
        if isinstance(params, dict):
            step.parameters = dict(params)
        intent = str(action.get("intent") or "").strip()
        if intent:
            step.action = intent
    return variant


def _step_to_action(step: Step | dict[str, Any]) -> dict[str, Any]:
    if isinstance(step, dict):
        capability = str(step.get("capability") or "unknown")
        params = dict(step.get("parameters") or {})
        action = str(step.get("action") or "")
    else:
        capability = str(step.capability or "unknown")
        params = dict(step.parameters or {})
        action = str(step.action or "")
    return {
        "kind": "capability",
        "capability": capability,
        "parameters": params,
        "intent": action[:120] or None,
    }


def _select_plan_by_rank(plan: Plan, candidates: list[dict[str, Any]], rank_report: RankReport, config: AdaptivePlanningConfig) -> Plan:
    if config.mode != "active":
        return plan
    if rank_report.selected_action not in {"simulate_alternative_path", "commit_current_step"}:
        return plan
    selected_id = str(rank_report.selected_candidate_id or "")
    if not selected_id:
        return plan
    if rank_report.selected_action == "simulate_alternative_path" and rank_report.score_delta_vs_current < float(
        config.thresholds.alternate_path_min_score_delta
    ):
        return plan
    for row in candidates:
        if str(row.get("candidate_id") or "") == selected_id and hasattr(row.get("plan_variant"), "model_copy"):
            return row["plan_variant"]
    return plan


def _model_dump(value: Any) -> dict[str, Any]:
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _avg(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _fingerprint(value: Any) -> str:
    import json
    import hashlib

    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
