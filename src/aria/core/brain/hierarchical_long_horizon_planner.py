"""Hierarchical / long-horizon planning over world-model simulations (Phase 49)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig
from aria.core.brain.hierarchical_planning_config import HierarchicalPlanningConfig
from aria.core.brain.model_based_planner import generate_and_rank_plans
from aria.core.brain.state import Plan, Step
from aria.core.schemas.execution import ActionSequenceScore


def generate_hierarchical_long_horizon_plan(
    planner_output: Plan,
    world_model_data: dict[str, Any] | None,
    config: HierarchicalPlanningConfig,
) -> dict[str, Any]:
    """Build hierarchical decomposition + propagated scores and optionally select a plan."""
    plan = planner_output
    if not config.enabled or config.mode == "disabled":
        return {
            "enabled": False,
            "mode": "disabled",
            "selected_plan": plan,
            "hierarchical_levels": {"high_level": [], "mid_level": [], "low_level": []},
            "ranked_hierarchical_paths": [],
            "ranked_low_level_candidates": [],
            "score_propagation": {},
            "simulation_trace_summaries": [],
            "world_model_planner_api": _world_model_planner_api_contract(enabled=False),
            "recovery_policy_defaults": _recovery_policy_defaults(config),
        }

    adaptive_cfg = _to_phase48_adaptive_config(config)
    ranked = generate_and_rank_plans(plan, world_model_data or {}, adaptive_cfg)
    selected_plan = ranked.get("selected_plan") if hasattr(ranked.get("selected_plan"), "model_copy") else plan
    if not config.enable_planner_hierarchical_selection or config.mode != "active":
        selected_plan = plan

    # Build hierarchy over the *selected* plan for consistent propagation.
    target_plan = selected_plan if hasattr(selected_plan, "steps") else plan
    low_nodes = _build_low_level_nodes(target_plan, config)
    mid_nodes = _build_mid_level_nodes(low_nodes, config)
    high_nodes = _build_high_level_nodes(mid_nodes, config)

    candidate_rows = _normalize_ranked_candidates(ranked)
    path_rankings = _rank_hierarchical_paths(candidate_rows, low_nodes, mid_nodes, high_nodes, config)
    propagation = _propagate_scores(high_nodes, mid_nodes, low_nodes, path_rankings, config)
    low_level_candidates = _build_low_level_action_candidates(candidate_rows, path_rankings, low_nodes, config)

    selected_changed = bool(
        hasattr(selected_plan, "steps")
        and [getattr(s, "capability", None) for s in getattr(selected_plan, "steps", [])[:5]]
        != [getattr(s, "capability", None) for s in getattr(plan, "steps", [])[:5]]
    )

    return {
        "enabled": True,
        "mode": config.mode,
        "selected_plan": selected_plan if hasattr(selected_plan, "steps") else plan,
        "selected_plan_changed": selected_changed,
        "hierarchical_levels": {
            "high_level": high_nodes,
            "mid_level": mid_nodes,
            "low_level": low_nodes,
        },
        "ranked_hierarchical_paths": path_rankings[: max(1, int(config.top_n_hierarchical_paths))],
        "ranked_low_level_candidates": low_level_candidates[: max(1, int(config.top_n_hierarchical_paths))],
        "score_propagation": propagation,
        "simulation_trace_summaries": list(ranked.get("simulation_trace_summaries") or [])[: max(1, int(config.top_n_hierarchical_paths))],
        "world_model_planner_api": _world_model_planner_api_contract(
            enabled=True,
            world_model_data=world_model_data or {},
            ranked=ranked,
            config=config,
        ),
        "recovery_policy_defaults": _recovery_policy_defaults(config),
        "phase48_rank_report": ranked.get("rank_report") or {},
        "phase48_ranked_plan_list": ranked.get("ranked_plan_list") or [],
        "phase48_rank_scores": ranked.get("rank_scores") or [],
    }


def _to_phase48_adaptive_config(config: HierarchicalPlanningConfig) -> AdaptivePlanningConfig:
    horizon = min(8, max(1, int(config.long_horizon_steps)))
    max_alts = min(20, max(1, int(config.max_hierarchical_candidates)))
    top_n = min(20, max(1, int(config.top_n_hierarchical_paths)))
    mode = "active" if config.mode == "active" and config.enable_planner_hierarchical_selection else "advisory"
    return AdaptivePlanningConfig.model_validate(
        {
            "enabled": True,
            "mode": mode,
            "simulation_horizon": horizon,
            "top_n_candidates": top_n,
            "max_plan_alternatives": max_alts,
        }
    )


def _build_low_level_nodes(plan: Plan, config: HierarchicalPlanningConfig) -> list[dict[str, Any]]:
    try:
        start = max(0, int(getattr(plan, "current_step_index", 0)))
    except (TypeError, ValueError):
        start = 0
    steps = list(getattr(plan, "steps", []) or [])[start : start + max(1, int(config.long_horizon_steps))]
    nodes: list[dict[str, Any]] = []
    for idx, step in enumerate(steps):
        sid = str(getattr(step, "step_id", f"low_{idx}"))
        cap = str(getattr(step, "capability", "unknown"))
        params = dict(getattr(step, "parameters", {}) or {})
        nodes.append(
            {
                "node_id": f"low_{idx}",
                "level": "low",
                "step_id": sid,
                "step_index_offset": idx,
                "capability": cap,
                "action": str(getattr(step, "action", "") or ""),
                "parameters_fingerprint": _fingerprint({"capability": cap, "parameters": params}),
                "status": str(getattr(step, "status", "pending")),
                "score_propagation": {},
            }
        )
    return nodes


def _build_mid_level_nodes(low_nodes: list[dict[str, Any]], config: HierarchicalPlanningConfig) -> list[dict[str, Any]]:
    span = max(1, int(config.mid_level_step_span))
    nodes: list[dict[str, Any]] = []
    for i in range(0, len(low_nodes), span):
        chunk = low_nodes[i : i + span]
        if not chunk:
            continue
        nodes.append(
            {
                "node_id": f"mid_{len(nodes)}",
                "level": "mid",
                "low_node_ids": [str(x.get("node_id")) for x in chunk],
                "start_low_index": i,
                "end_low_index": i + len(chunk) - 1,
                "sequence_capabilities": [str(x.get("capability") or "") for x in chunk],
                "title": " -> ".join(str(x.get("capability") or "") for x in chunk),
                "score_propagation": {},
            }
        )
    return nodes


def _build_high_level_nodes(mid_nodes: list[dict[str, Any]], config: HierarchicalPlanningConfig) -> list[dict[str, Any]]:
    groups = max(1, int(config.high_level_mid_groups))
    nodes: list[dict[str, Any]] = []
    for i in range(0, len(mid_nodes), groups):
        chunk = mid_nodes[i : i + groups]
        if not chunk:
            continue
        cap_seq: list[str] = []
        low_ids: list[str] = []
        for row in chunk:
            cap_seq.extend([str(x) for x in list(row.get("sequence_capabilities") or [])])
            low_ids.extend([str(x) for x in list(row.get("low_node_ids") or [])])
        nodes.append(
            {
                "node_id": f"high_{len(nodes)}",
                "level": "high",
                "mid_node_ids": [str(x.get("node_id")) for x in chunk],
                "low_node_ids": low_ids,
                "sequence_capabilities": cap_seq,
                "goal_stub": f"chunk:{len(nodes)}",
                "title": " / ".join(str(x.get("title") or "") for x in chunk),
                "score_propagation": {},
            }
        )
    return nodes


def _normalize_ranked_candidates(ranked: dict[str, Any]) -> list[dict[str, Any]]:
    rank_report = ranked.get("rank_report") if isinstance(ranked, dict) else None
    rows = []
    if isinstance(rank_report, dict):
        candidates = rank_report.get("ranked_candidates")
        if isinstance(candidates, list):
            for idx, row in enumerate(candidates):
                if not isinstance(row, dict):
                    continue
                seq = [dict(x) for x in list(row.get("action_sequence") or []) if isinstance(x, dict)]
                rows.append(
                    {
                        "path_id": str(row.get("candidate_id") or f"path_{idx}"),
                        "rank": idx + 1,
                        "score": float(row.get("score") or 0.0),
                        "semantic_success_likelihood": float(row.get("semantic_success_likelihood") or 0.0),
                        "unified_failure_risk": float(row.get("unified_failure_risk") or 0.0),
                        "structural_drift_risk": float(row.get("structural_drift_risk") or 0.0),
                        "environment_effect_score": float(row.get("environment_effect_score") or 0.0),
                        "observable_effect_confidence": float(row.get("observable_effect_confidence") or 0.0),
                        "observable_state_diff_significance": float(row.get("observable_state_diff_significance") or 0.0),
                        "memory_similarity": float(row.get("memory_similarity") or 0.0),
                        "candidate_kind": str(row.get("candidate_kind") or "plan"),
                        "source": str(row.get("source") or ""),
                        "action_sequence": seq,
                    }
                )
    return rows


def _rank_hierarchical_paths(
    candidate_rows: list[dict[str, Any]],
    low_nodes: list[dict[str, Any]],
    mid_nodes: list[dict[str, Any]],
    high_nodes: list[dict[str, Any]],
    config: HierarchicalPlanningConfig,
) -> list[dict[str, Any]]:
    low_caps = [str(x.get("capability") or "") for x in low_nodes]
    rankings: list[dict[str, Any]] = []
    for row in candidate_rows[: max(1, int(config.max_hierarchical_candidates))]:
        seq_caps = [str((a or {}).get("capability") or "") for a in list(row.get("action_sequence") or []) if isinstance(a, dict)]
        overlap = _prefix_overlap(low_caps, seq_caps)
        confidence = _clamp01(
            0.5 * float(row.get("observable_effect_confidence") or 0.0)
            + 0.3 * float(row.get("memory_similarity") or 0.0)
            + 0.2 * overlap
        )
        uncertainty = _clamp01(1.0 - confidence)
        weights = config.weights
        high_score = _aggregate_level_score(row, overlap, level="high")
        mid_score = _aggregate_level_score(row, overlap, level="mid")
        low_score = _aggregate_level_score(row, overlap, level="low")
        composite = (
            float(weights.high_level_score) * high_score
            + float(weights.mid_level_score) * mid_score
            + float(weights.low_level_score) * low_score
            + float(weights.prediction_confidence) * confidence
            - float(weights.uncertainty_penalty) * uncertainty
        )
        if row.get("unified_failure_risk") is not None:
            composite -= float(weights.divergence_penalty) * _clamp01(float(row.get("unified_failure_risk") or 0.0))
        rankings.append(
            {
                **row,
                "prefix_overlap": round(overlap, 6),
                "prediction_confidence": round(confidence, 6),
                "prediction_uncertainty": round(uncertainty, 6),
                "high_level_score": round(high_score, 6),
                "mid_level_score": round(mid_score, 6),
                "low_level_score": round(low_score, 6),
                "hierarchical_composite_score": round(composite, 6),
                "high_level_refs": _matching_high_nodes(high_nodes, seq_caps),
                "mid_level_refs": _matching_mid_nodes(mid_nodes, seq_caps),
                "low_level_refs": _matching_low_nodes(low_nodes, seq_caps),
            }
        )
    rankings.sort(
        key=lambda r: (
            -float(r.get("hierarchical_composite_score") or 0.0),
            -float(r.get("score") or 0.0),
            int(r.get("rank") or 9999),
            str(r.get("path_id") or ""),
        )
    )
    for idx, row in enumerate(rankings, start=1):
        row["hierarchical_rank"] = idx
    return rankings


def _propagate_scores(
    high_nodes: list[dict[str, Any]],
    mid_nodes: list[dict[str, Any]],
    low_nodes: list[dict[str, Any]],
    path_rankings: list[dict[str, Any]],
    config: HierarchicalPlanningConfig,
) -> dict[str, Any]:
    top_paths = path_rankings[: max(1, int(config.top_n_hierarchical_paths))]

    def _node_propagation(node_id: str, rows: list[dict[str, Any]], ref_key: str) -> dict[str, Any]:
        matches = [r for r in rows if node_id in [str(x) for x in list(r.get(ref_key) or [])]]
        if not matches:
            return {
                "match_count": 0,
                "propagated_score": 0.0,
                "mean_semantic_success_likelihood": 0.0,
                "mean_unified_failure_risk": 0.0,
                "mean_prediction_confidence": 0.0,
            }
        return {
            "match_count": len(matches),
            "propagated_score": round(sum(float(r.get("hierarchical_composite_score") or 0.0) for r in matches) / len(matches), 6),
            "mean_semantic_success_likelihood": round(
                sum(float(r.get("semantic_success_likelihood") or 0.0) for r in matches) / len(matches), 6
            ),
            "mean_unified_failure_risk": round(
                sum(float(r.get("unified_failure_risk") or 0.0) for r in matches) / len(matches), 6
            ),
            "mean_prediction_confidence": round(
                sum(float(r.get("prediction_confidence") or 0.0) for r in matches) / len(matches), 6
            ),
        }

    high_out: list[dict[str, Any]] = []
    for node in high_nodes:
        prop = _node_propagation(str(node.get("node_id")), top_paths, "high_level_refs")
        row = dict(node)
        row["score_propagation"] = prop
        high_out.append(row)

    mid_out: list[dict[str, Any]] = []
    for node in mid_nodes:
        prop = _node_propagation(str(node.get("node_id")), top_paths, "mid_level_refs")
        row = dict(node)
        row["score_propagation"] = prop
        mid_out.append(row)

    low_out: list[dict[str, Any]] = []
    for node in low_nodes:
        prop = _node_propagation(str(node.get("node_id")), top_paths, "low_level_refs")
        row = dict(node)
        row["score_propagation"] = prop
        low_out.append(row)

    best = top_paths[0] if top_paths else {}
    return {
        "high_level": high_out,
        "mid_level": mid_out,
        "low_level": low_out,
        "best_hierarchical_path": {
            "path_id": best.get("path_id"),
            "hierarchical_rank": best.get("hierarchical_rank"),
            "hierarchical_composite_score": best.get("hierarchical_composite_score"),
            "high_level_refs": best.get("high_level_refs") or [],
            "mid_level_refs": best.get("mid_level_refs") or [],
            "low_level_refs": best.get("low_level_refs") or [],
        },
    }


def _build_low_level_action_candidates(
    candidate_rows: list[dict[str, Any]],
    path_rankings: list[dict[str, Any]],
    low_nodes: list[dict[str, Any]],
    config: HierarchicalPlanningConfig,
) -> list[dict[str, Any]]:
    low_index = {str(node.get("node_id")): dict(node.get("score_propagation") or {}) for node in low_nodes}
    by_id = {str(r.get("path_id")): r for r in path_rankings}
    out: list[dict[str, Any]] = []
    for row in candidate_rows[: max(1, int(config.top_n_hierarchical_paths))]:
        path_id = str(row.get("path_id") or "")
        ranked = by_id.get(path_id, row)
        seq = [dict(x) for x in list(row.get("action_sequence") or []) if isinstance(x, dict)]
        if not seq:
            continue
        first = seq[0]
        low_refs = [str(x) for x in list(ranked.get("low_level_refs") or [])]
        low_props = [low_index.get(ref, {}) for ref in low_refs]
        out.append(
            {
                "candidate_id": path_id,
                "source": "hierarchical_long_horizon",
                "candidate_kind": "step",
                "capability": str(first.get("capability") or ""),
                "action_sequence": [first],
                "hierarchical_rank": int(ranked.get("hierarchical_rank") or 0),
                "hierarchical_composite_score": float(ranked.get("hierarchical_composite_score") or 0.0),
                "prediction_confidence": float(ranked.get("prediction_confidence") or 0.0),
                "prediction_uncertainty": float(ranked.get("prediction_uncertainty") or 0.0),
                "score_propagation": {
                    "low_level_refs": low_refs,
                    "mean_low_propagated_score": round(
                        sum(float((p or {}).get("propagated_score") or 0.0) for p in low_props) / max(1, len(low_props)),
                        6,
                    ),
                },
            }
        )
    return out


def _aggregate_level_score(candidate: dict[str, Any], overlap: float, *, level: str) -> float:
    base = float(candidate.get("score") or 0.0)
    semantic = _clamp01(float(candidate.get("semantic_success_likelihood") or 0.0))
    failure = _clamp01(float(candidate.get("unified_failure_risk") or 0.0))
    effect = _clamp01(float(candidate.get("environment_effect_score") or 0.0))
    if level == "high":
        return _clamp01(0.45 * semantic + 0.35 * (1.0 - failure) + 0.2 * overlap)
    if level == "mid":
        return _clamp01(0.4 * semantic + 0.3 * effect + 0.3 * overlap)
    return _clamp01(0.5 * effect + 0.25 * semantic + 0.25 * (1.0 - failure) + base * 0.0)


def _matching_high_nodes(high_nodes: list[dict[str, Any]], seq_caps: list[str]) -> list[str]:
    return [str(node.get("node_id")) for node in high_nodes if _sequence_overlap(node.get("sequence_capabilities"), seq_caps) > 0]


def _matching_mid_nodes(mid_nodes: list[dict[str, Any]], seq_caps: list[str]) -> list[str]:
    return [str(node.get("node_id")) for node in mid_nodes if _sequence_overlap(node.get("sequence_capabilities"), seq_caps) > 0]


def _matching_low_nodes(low_nodes: list[dict[str, Any]], seq_caps: list[str]) -> list[str]:
    caps = set(seq_caps)
    return [str(node.get("node_id")) for node in low_nodes if str(node.get("capability") or "") in caps]


def _sequence_overlap(node_caps: Any, seq_caps: list[str]) -> int:  # noqa: ANN401
    a = [str(x) for x in list(node_caps or [])]
    b = [str(x) for x in list(seq_caps or [])]
    return sum(1 for x, y in zip(a, b) if x == y)


def _prefix_overlap(plan_caps: list[str], seq_caps: list[str]) -> float:
    if not plan_caps or not seq_caps:
        return 0.0
    match = 0
    for a, b in zip(plan_caps, seq_caps):
        if str(a) != str(b):
            break
        match += 1
    return _clamp01(match / max(1, min(len(plan_caps), len(seq_caps))))


def _world_model_planner_api_contract(
    *,
    enabled: bool,
    world_model_data: dict[str, Any] | None = None,
    ranked: dict[str, Any] | None = None,
    config: HierarchicalPlanningConfig | None = None,
) -> dict[str, Any]:
    if not enabled:
        return {
            "enabled": False,
            "interface_version": "phase49.hierarchical.world_model_planner_api.v1",
            "inputs": {},
            "outputs": {},
        }
    wm = dict(world_model_data or {})
    return {
        "enabled": True,
        "interface_version": "phase49.hierarchical.world_model_planner_api.v1",
        "inputs": {
            "current_state_summary_fields": sorted(list(((wm.get("current_state") or {}).keys() if isinstance(wm.get("current_state"), dict) else []))),
            "world_memory_present": isinstance(wm.get("world_memory"), dict),
            "long_horizon_steps": int(getattr(config, "long_horizon_steps", 0) or 0),
            "max_hierarchical_candidates": int(getattr(config, "max_hierarchical_candidates", 0) or 0),
        },
        "simulation_trace_schema": {
            "trajectory_fingerprint": "str",
            "horizon": "int",
            "predicted_semantic_success_likelihood": "float[0..1]",
            "predicted_failure_risk": "float[0..1]",
        },
        "score_propagation_schema": {
            "high_level": "list[node.score_propagation]",
            "mid_level": "list[node.score_propagation]",
            "low_level": "list[node.score_propagation]",
            "best_hierarchical_path": "dict",
        },
        "outputs": {
            "phase48_ranked_plan_list_count": len(list((ranked or {}).get("ranked_plan_list") or [])),
            "phase48_rank_scores_count": len(list((ranked or {}).get("rank_scores") or [])),
        },
    }


def _recovery_policy_defaults(config: HierarchicalPlanningConfig) -> dict[str, Any]:
    return {
        "enabled": bool(config.enable_executor_divergence_recovery),
        "enforcement_mode": str(config.recovery_enforcement_mode),
        "thresholds": config.recovery_thresholds.model_dump(mode="json"),
        "actions": [
            "none",
            "retry_with_alternative",
            "replan",
            "wait_for_human_approval",
            "abort_task",
        ],
    }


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


def _fingerprint(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

