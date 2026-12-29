"""Cross-view simulation engine and planner augmentation (Phase 50)."""

from __future__ import annotations

import copy
from typing import Any

from aria.core.brain.state import Plan
from aria.world_model.multi_view import (
    MultiViewWorldModel,
    MultiViewWorldModelConfig,
    load_multi_view_world_model_config,
)
from aria.world_model.scoring_utils import (
    aggregate_cross_view_score,
    degrade_to_local_view,
    rank_cross_view_candidates,
    use_single_view_simulation,
)


def simulate_cross_view(
    world_model: MultiViewWorldModel,
    base_context: dict[str, Any] | None,
    view_list: list[str],
    horizon: int,
    *,
    action_sequence: list[dict[str, Any]] | None = None,
    config: MultiViewWorldModelConfig | None = None,
) -> dict[str, Any]:
    """Simulate multiple views and return trajectories/alignment/confidence (deterministic)."""
    cfg = config or MultiViewWorldModelConfig()
    ctx = dict(base_context or {})
    sequence = [dict(x) for x in list(action_sequence or []) if isinstance(x, dict)]
    if sequence:
        ctx["action"] = sequence[0]
    views = [str(v) for v in (view_list or []) if str(v)] or list(cfg.view_list)
    h = max(1, int(horizon))

    telemetry_events: list[dict[str, Any]] = [
        {"event_name": "MULTI_VIEW_PREDICTION_STARTED", "view_tags": list(views), "horizon": h}
    ]

    per_view: dict[str, dict[str, Any]] = {}
    for view_id in views:
        per_view[view_id] = world_model.predict(view_id, ctx, horizon=h, related_views=[v for v in views if v != view_id])

    pairwise_alignment: list[dict[str, Any]] = []
    align_scores: list[float] = []
    for i, a in enumerate(views):
        for b in views[i + 1 :]:
            score = _pair_alignment_score(per_view.get(a) or {}, per_view.get(b) or {})
            pairwise_alignment.append({"view_a": a, "view_b": b, "alignment_score": round(score, 6)})
            align_scores.append(score)

    prediction_confidence = _mean([float((per_view.get(v) or {}).get("prediction_confidence_score") or 0.0) for v in views])
    uncertainty = 1.0 - prediction_confidence
    alignment_score = _mean(align_scores)

    local_view_id = _pick_view(views, contains="local") or (views[0] if views else "local_agent")
    global_view_id = _pick_view(views, contains="global") or (views[1] if len(views) > 1 else local_view_id)
    local_view = per_view.get(local_view_id) or {}
    global_view = per_view.get(global_view_id) or local_view

    local_score = _prediction_outcome_score(local_view)
    global_score = _prediction_outcome_score(global_view)
    worst_case = min([_prediction_outcome_score(per_view.get(v) or {}) for v in views] or [0.0])
    avg_outcome = _mean([_prediction_outcome_score(per_view.get(v) or {}) for v in views])

    result = {
        "view_list": list(views),
        "horizon": h,
        "predicted_trajectories_per_view": {
            view_id: {
                "future_state_vectors": list((pred or {}).get("future_state_vectors") or []),
                "prediction_confidence_score": float((pred or {}).get("prediction_confidence_score") or 0.0),
                "prediction_uncertainty_score": float((pred or {}).get("prediction_uncertainty_score") or 0.0),
                "cross_view_alignment_vectors": dict((pred or {}).get("cross_view_alignment_vectors") or {}),
            }
            for view_id, pred in per_view.items()
        },
        "alignment_scores_between_views": pairwise_alignment,
        "cross_view_alignment_score": round(alignment_score, 6),
        "prediction_confidence_score": round(_clamp01(prediction_confidence), 6),
        "prediction_uncertainty_score": round(_clamp01(uncertainty), 6),
        "local_view_id": local_view_id,
        "global_view_id": global_view_id,
        "local_view_score": round(_clamp01(local_score), 6),
        "global_view_score": round(_clamp01(global_score), 6),
        "worst_case_outcome_score": round(_clamp01(worst_case), 6),
        "average_prediction_outcome_score": round(_clamp01(avg_outcome), 6),
        "single_view_mode": False,
        "fallback": {"applied": False},
        "telemetry_events": telemetry_events,
    }

    if result["prediction_confidence_score"] < float(cfg.thresholds.confidence_single_view_threshold):
        result = use_single_view_simulation(
            result,
            selected_view_id=local_view_id,
            threshold=float(cfg.thresholds.confidence_single_view_threshold),
            reason="prediction_confidence_below_threshold",
        )

    result["telemetry_events"] = list(result.get("telemetry_events") or []) + [
        {
            "event_name": "MULTI_VIEW_PREDICTION_COMPLETED",
            "view_tags": list(views),
            "prediction_confidence_score": result.get("prediction_confidence_score"),
            "single_view_mode": bool(result.get("single_view_mode")),
        }
    ]
    result["result_fingerprint"] = _fingerprint(result)
    return result


def augment_hierarchical_planning_with_cross_view(
    *,
    diagnostics: dict[str, Any],
    plan: Plan,
    state: dict[str, Any],
) -> dict[str, Any]:
    """Augment hierarchical planning diagnostics with cross-view simulation and scoring."""
    cfg = load_multi_view_world_model_config(state)
    if not cfg.enabled:
        out = dict(diagnostics)
        out["multi_view_world_model"] = {"enabled": False, "mode": cfg.mode, "diagnostics": {"reason": "multi_view_world_model_disabled"}}
        return {"diagnostics": out, "selected_plan": plan, "multi_view_world_memory": (state.get("memory_context") or {}).get("multi_view_world_memory", {})}

    memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
    raw_mv_store = memory_context.get("multi_view_world_memory") if isinstance(memory_context, dict) else None
    if isinstance(raw_mv_store, dict):
        world_model = MultiViewWorldModel.from_store(raw_mv_store)
    else:
        world_model = MultiViewWorldModel.bootstrap_from_world_memory(
            memory_context.get("world_memory") if isinstance(memory_context, dict) else {},
            view_list=list(cfg.view_list),
            max_transitions=int(cfg.max_view_transitions),
        )

    current_observation = state.get("current_observation") if isinstance(state.get("current_observation"), dict) else {}
    base_context = {
        "domain": str(state.get("domain") or "unknown"),
        "state_fingerprint": str(current_observation.get("state_fingerprint") or current_observation.get("page_url") or current_observation.get("window_title") or "planning"),
        "primary_signature": str(current_observation.get("primary_signature") or current_observation.get("page_url") or current_observation.get("window_title") or "planning"),
        "affordance_signature": _affordance_signature(current_observation),
    }

    rows = [dict(x) for x in list(diagnostics.get("ranked_hierarchical_paths") or []) if isinstance(x, dict)]
    augmented_rows: list[dict[str, Any]] = []
    score_logs: list[dict[str, Any]] = []
    telemetry_events: list[dict[str, Any]] = []

    for row in rows[: max(1, int(cfg.max_candidates))]:
        action_seq = [dict(x) for x in list(row.get("action_sequence") or []) if isinstance(x, dict)]
        sim = simulate_cross_view(
            world_model,
            base_context,
            list(cfg.view_list),
            int(min(cfg.default_horizon, max(1, len(action_seq) or cfg.default_horizon))),
            action_sequence=action_seq,
            config=cfg,
        )
        telemetry_events.extend([dict(x) for x in list(sim.get("telemetry_events") or []) if isinstance(x, dict)])

        score_summary = aggregate_cross_view_score(
            local_view_score=float(sim.get("local_view_score") or 0.0),
            global_view_score=float(sim.get("global_view_score") or 0.0),
            cross_view_alignment_score=float(sim.get("cross_view_alignment_score") or 0.0),
            prediction_confidence_score=float(sim.get("prediction_confidence_score") or 0.0),
            worst_case_outcome_score=float(sim.get("worst_case_outcome_score") or 0.0),
            average_prediction_outcome_score=float(sim.get("average_prediction_outcome_score") or 0.0),
            weights=cfg.scoring_weights.model_dump(mode="json"),
        )
        if float(score_summary.get("cross_view_alignment_score") or 0.0) < float(cfg.thresholds.alignment_degrade_threshold):
            score_summary = degrade_to_local_view(
                score_summary,
                threshold=float(cfg.thresholds.alignment_degrade_threshold),
                reason="cross_view_alignment_below_threshold",
            )

        augmented = dict(row)
        augmented.update(
            {
                "local_view_score": score_summary.get("local_view_score"),
                "global_view_score": score_summary.get("global_view_score"),
                "cross_view_alignment_score": score_summary.get("cross_view_alignment_score"),
                "prediction_confidence_score": score_summary.get("prediction_confidence_score"),
                "worst_case_outcome_score": score_summary.get("worst_case_outcome_score"),
                "average_prediction_outcome_score": score_summary.get("average_prediction_outcome_score"),
                "cross_view_final_score": score_summary.get("final_score"),
                "cross_view_score_summary": score_summary,
                "cross_view_simulation": {
                    "cross_view_alignment_score": sim.get("cross_view_alignment_score"),
                    "prediction_confidence_score": sim.get("prediction_confidence_score"),
                    "single_view_mode": sim.get("single_view_mode"),
                    "fallback": sim.get("fallback"),
                    "view_list": sim.get("view_list"),
                },
            }
        )
        augmented_rows.append(augmented)
        score_logs.append(
            {
                "event_name": "CROSS_VIEW_SCORE_EMITTED",
                "path_id": str(row.get("path_id") or ""),
                "view_scores": {
                    "local_view_score": score_summary.get("local_view_score"),
                    "global_view_score": score_summary.get("global_view_score"),
                    "cross_view_alignment_score": score_summary.get("cross_view_alignment_score"),
                    "prediction_confidence_score": score_summary.get("prediction_confidence_score"),
                },
                "final_score": score_summary.get("final_score"),
                "fallback_applied": score_summary.get("fallback_applied"),
            }
        )

    ranked_rows = rank_cross_view_candidates(augmented_rows)
    top = ranked_rows[0] if ranked_rows else {}
    current = next((r for r in ranked_rows if str(r.get("path_id") or "") == "candidate_current"), {}) or {}
    selected_plan = plan
    selected_changed = False
    if cfg.mode == "active" and cfg.enable_planner_selection and ranked_rows:
        delta = float(top.get("cross_view_final_score") or 0.0) - float(current.get("cross_view_final_score") or 0.0)
        if delta >= float(cfg.thresholds.planner_selection_min_score_delta):
            seq = [dict(x) for x in list(top.get("action_sequence") or []) if isinstance(x, dict)]
            selected_plan = _apply_sequence_to_plan(plan, seq)
            selected_changed = True

    out = copy.deepcopy(diagnostics)
    out["ranked_hierarchical_paths"] = ranked_rows
    out["cross_view_ranked_paths"] = ranked_rows
    out["cross_view_score_logs"] = score_logs
    out["multi_view_telemetry_events"] = telemetry_events + score_logs
    out["cross_view_view_list"] = list(cfg.view_list)
    out["cross_view_summary"] = {
        "enabled": True,
        "mode": cfg.mode,
        "view_list": list(cfg.view_list),
        "ranked_path_count": len(ranked_rows),
        "top_path_id": str(top.get("path_id") or ""),
        "top_cross_view_final_score": float(top.get("cross_view_final_score") or 0.0),
        "top_cross_view_alignment_score": float(top.get("cross_view_alignment_score") or 0.0),
        "top_prediction_confidence_score": float(top.get("prediction_confidence_score") or 0.0),
        "selected_plan_changed_by_cross_view": bool(selected_changed),
        "telemetry_event_names": [str((e or {}).get("event_name") or "") for e in (telemetry_events + score_logs)],
    }
    score_prop = out.get("score_propagation") if isinstance(out.get("score_propagation"), dict) else {}
    score_prop["cross_view"] = {
        "best_hierarchical_path_id": str(top.get("path_id") or ""),
        "best_cross_view_final_score": float(top.get("cross_view_final_score") or 0.0),
        "best_alignment_score": float(top.get("cross_view_alignment_score") or 0.0),
        "best_prediction_confidence_score": float(top.get("prediction_confidence_score") or 0.0),
        "view_list": list(cfg.view_list),
    }
    out["score_propagation"] = score_prop
    world_api = out.get("world_model_planner_api") if isinstance(out.get("world_model_planner_api"), dict) else {}
    world_api["phase50_cross_view_interface_version"] = "phase50.cross_view_engine.v1"
    world_api["cross_view_enabled"] = True
    world_api["cross_view_views"] = list(cfg.view_list)
    out["world_model_planner_api"] = world_api
    out["selected_plan_changed"] = bool(out.get("selected_plan_changed")) or selected_changed
    out["selected_plan"] = selected_plan
    out["multi_view_world_model"] = {
        **(out.get("cross_view_summary") or {}),
        "world_model_store_index": (world_model.to_store().get("index") if isinstance(world_model.to_store(), dict) else {}),
    }

    return {"diagnostics": out, "selected_plan": selected_plan, "multi_view_world_memory": world_model.to_store()}


def _pair_alignment_score(a_pred: dict[str, Any], b_pred: dict[str, Any]) -> float:
    a_rows = list((a_pred or {}).get("future_state_vectors") or [])
    b_rows = list((b_pred or {}).get("future_state_vectors") or [])
    if not a_rows or not b_rows:
        return 0.0
    scores: list[float] = []
    for a, b in zip(a_rows, b_rows, strict=False):
        a_sig = str((a or {}).get("state_signature") or "")
        b_sig = str((b or {}).get("state_signature") or "")
        if not a_sig or not b_sig:
            scores.append(0.0)
        elif a_sig == b_sig:
            scores.append(1.0)
        else:
            scores.append(len(set(a_sig[:16]).intersection(set(b_sig[:16]))) / max(1, len(set(a_sig[:16]).union(set(b_sig[:16])))))
    return _mean(scores)


def _prediction_outcome_score(pred: dict[str, Any]) -> float:
    success = 1.0 - float(pred.get("prediction_uncertainty_score") or 0.0)
    vectors = [dict(x) for x in list(pred.get("future_state_vectors") or []) if isinstance(x, dict)]
    sem = _mean([float(v.get("semantic_success_likelihood") or 0.0) for v in vectors])
    fail = _mean([float(v.get("failure_risk") or 0.0) for v in vectors])
    effect = _mean([float(v.get("effect_score") or 0.0) for v in vectors])
    return _clamp01(0.4 * sem + 0.3 * (1.0 - fail) + 0.2 * effect + 0.1 * success)


def _pick_view(views: list[str], *, contains: str) -> str | None:
    needle = str(contains or "").lower()
    for view in views:
        if needle in str(view).lower():
            return str(view)
    return None


def _apply_sequence_to_plan(plan: Plan, sequence: list[dict[str, Any]]) -> Plan:
    variant = plan.model_copy(deep=True)
    idx = int(getattr(variant, "current_step_index", 0) or 0)
    for offset, action in enumerate(sequence):
        pos = idx + offset
        if pos >= len(variant.steps):
            break
        step = variant.steps[pos]
        step.capability = str(action.get("capability") or step.capability)
        if isinstance(action.get("parameters"), dict):
            step.parameters = dict(action.get("parameters") or {})
        intent = str(action.get("intent") or "").strip()
        if intent:
            step.action = intent[:120]
    return variant


def _affordance_signature(obs: dict[str, Any]) -> str:
    refs = list(obs.get("visible_ui_refs") or obs.get("clickable_elements") or [])
    return "|".join(str(x) for x in refs[:8])


def _mean(values: list[float]) -> float:
    rows = [float(v) for v in values]
    return (sum(rows) / len(rows)) if rows else 0.0


def _clamp01(v: float) -> float:
    if v <= 0.0:
        return 0.0
    if v >= 1.0:
        return 1.0
    return float(v)


def _fingerprint(value: Any) -> str:
    import hashlib
    import json

    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
