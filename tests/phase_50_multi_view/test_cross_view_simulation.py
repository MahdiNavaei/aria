from __future__ import annotations

from aria.core.brain.world_memory import append_transition
from aria.world_model.cross_view_engine import simulate_cross_view
from aria.world_model.multi_view import MultiViewWorldModel, MultiViewWorldModelConfig


def _state(sig: str, affordance: str = "search") -> dict:
    return {"domain": "web", "state_fingerprint": sig, "primary_signature": sig, "affordance_signature": affordance}


def _seed_model() -> MultiViewWorldModel:
    store = None
    for i in range(4):
        store = append_transition(
            store,
            state=_state(f"s{i}"),
            action={"capability": "web.agent", "parameters": {"instruction": "open product"}},
            next_state=_state(f"s{i+1}", affordance="listing" if i < 2 else "offers"),
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    return MultiViewWorldModel.bootstrap_from_world_memory(store)


# Cross-View Simulation category (8 tests)

def test_cross_view_simulation_returns_trajectory_sets_per_view() -> None:
    wm = _seed_model()
    cfg = MultiViewWorldModelConfig.model_validate({"enabled": True, "mode": "advisory", "thresholds": {"confidence_single_view_threshold": 0.0}})
    out = simulate_cross_view(
        wm,
        {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"},
        ["local_agent", "global_state"],
        2,
        config=cfg,
    )
    assert set(out["predicted_trajectories_per_view"].keys()) == {"local_agent", "global_state"}


def test_cross_view_simulation_alignment_scores_present() -> None:
    wm = _seed_model()
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, ["local_agent", "global_state", "external_observer"], 2)
    assert isinstance(out["alignment_scores_between_views"], list)
    assert out["alignment_scores_between_views"]


def test_cross_view_simulation_prediction_confidence_in_range() -> None:
    wm = _seed_model()
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, ["local_agent", "global_state"], 3)
    assert 0.0 <= out["prediction_confidence_score"] <= 1.0
    assert 0.0 <= out["prediction_uncertainty_score"] <= 1.0


def test_cross_view_simulation_horizon_respected_per_view() -> None:
    wm = _seed_model()
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, ["local_agent"], 4)
    rows = out["predicted_trajectories_per_view"]["local_agent"]["future_state_vectors"]
    assert len(rows) == 4


def test_cross_view_simulation_deterministic_for_same_inputs() -> None:
    wm = _seed_model()
    ctx = {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}
    a = simulate_cross_view(wm, ctx, ["local_agent", "global_state", "latent_system"], 2)
    b = simulate_cross_view(wm, ctx, ["local_agent", "global_state", "latent_system"], 2)
    assert a == b


def test_cross_view_simulation_single_view_fallback_triggers_on_low_confidence() -> None:
    wm = MultiViewWorldModel()  # empty model => low confidence
    cfg = MultiViewWorldModelConfig.model_validate({"enabled": True, "mode": "active", "thresholds": {"confidence_single_view_threshold": 0.8}})
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "u0", "primary_signature": "u0"}, ["local_agent", "global_state"], 2, config=cfg)
    assert out["single_view_mode"] is True
    assert (out.get("fallback") or {}).get("applied") is True


def test_cross_view_simulation_logs_required_telemetry_event_names() -> None:
    wm = _seed_model()
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, ["local_agent", "global_state"], 2)
    names = [str((e or {}).get("event_name") or "") for e in out.get("telemetry_events") or []]
    assert "MULTI_VIEW_PREDICTION_STARTED" in names
    assert "MULTI_VIEW_PREDICTION_COMPLETED" in names


def test_cross_view_simulation_returns_alignment_vectors_per_view_prediction() -> None:
    wm = _seed_model()
    out = simulate_cross_view(wm, {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, ["local_agent", "global_state", "external_observer"], 2)
    local_pred = out["predicted_trajectories_per_view"]["local_agent"]
    assert isinstance(local_pred.get("cross_view_alignment_vectors"), dict)
    assert "global_state" in local_pred["cross_view_alignment_vectors"]
