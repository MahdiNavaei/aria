from __future__ import annotations

from aria.core.brain.world_memory import append_transition
from aria.world_model.multi_view import MultiViewWorldModel, MultiViewWorldModelConfig, load_multi_view_world_model_config


def _state(sig: str, affordance: str = "search") -> dict:
    return {"domain": "web", "state_fingerprint": sig, "primary_signature": sig, "affordance_signature": affordance}


def _seed_world_memory(count: int = 3):
    store = None
    for i in range(count):
        store = append_transition(
            store,
            state=_state(f"s{i}"),
            action={"capability": "web.navigate", "parameters": {"url": f"https://e{i}.com"}},
            next_state=_state(f"s{i+1}", affordance="listing"),
            diff_report={"diff_type": "web", "effect_occurred": True, "domain_hint": "web"},
            semantic_success=True,
            unified_failure_type="none",
        )
    return store


# Multi-View API category (6 tests)

def test_multi_view_api_config_loader_defaults_disabled() -> None:
    cfg = load_multi_view_world_model_config({"user_preferences": {}})
    assert isinstance(cfg, MultiViewWorldModelConfig)
    assert cfg.enabled is False
    assert cfg.mode == "disabled"


def test_multi_view_api_config_loader_parses_user_preferences() -> None:
    cfg = load_multi_view_world_model_config({"user_preferences": {"multi_view_world_model": {"enabled": True, "mode": "advisory"}}})
    assert cfg.enabled is True
    assert cfg.mode == "advisory"


def test_multi_view_api_bootstrap_creates_view_tagged_memory_entries() -> None:
    wm = MultiViewWorldModel.bootstrap_from_world_memory(_seed_world_memory(2))
    store = wm.to_store()
    assert "views" in store
    assert set(wm.list_views()) >= {"local_agent", "global_state", "external_observer", "latent_system"}
    for view_id in wm.list_views():
        transitions = (((store.get("views") or {}).get(view_id) or {}).get("transitions") or [])
        assert transitions
        assert all((t.get("metadata") or {}).get("view_id") == view_id for t in transitions)


def test_multi_view_api_predict_returns_future_vectors_and_alignment_vectors() -> None:
    wm = MultiViewWorldModel.bootstrap_from_world_memory(_seed_world_memory(4))
    pred = wm.predict("local_agent", {"domain": "web", "state_fingerprint": "s0", "primary_signature": "s0"}, horizon=2)
    assert pred["view_id"] == "local_agent"
    assert len(pred["future_state_vectors"]) == 2
    assert isinstance(pred["cross_view_alignment_vectors"], dict)
    assert 0.0 <= pred["prediction_confidence_score"] <= 1.0


def test_multi_view_api_update_stores_per_view_transition_and_index() -> None:
    wm = MultiViewWorldModel()
    wm.update(
        "local_agent",
        {
            "pre_state": _state("x0"),
            "action": {"capability": "web.extract", "parameters": {"instruction": "extract"}},
            "post_state": _state("x1", affordance="offers"),
            "state_diff_report": {"diff_type": "web", "effect_occurred": True},
            "semantic_success": True,
        },
    )
    store = wm.to_store()
    assert store["index"]["view_count"] >= 1
    assert store["index"]["transition_count"] >= 1
    assert (((store["views"]["local_agent"]).get("last_transition") or {}).get("domain")) == "web"


def test_multi_view_api_replay_and_batch_training_payloads_are_deterministic() -> None:
    wm = MultiViewWorldModel.bootstrap_from_world_memory(_seed_world_memory(5))
    a = wm.batch_training_payloads(batch_size=2)
    b = wm.batch_training_payloads(batch_size=2)
    assert a == b
    assert "batches" in a and a["batches"]
    assert "replay_fingerprint" in a
