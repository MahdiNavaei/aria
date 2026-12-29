from __future__ import annotations

from aria.core.brain.runtime_preferences import build_runtime_user_preferences


def test_runtime_preferences_enable_targeted_learning_defaults() -> None:
    prefs = build_runtime_user_preferences(None)
    assert prefs["adaptive_model_based_planning"]["enabled"] is True
    assert prefs["hierarchical_long_horizon_planning"]["enabled"] is True
    assert prefs["planner_policy_learning"]["rollout_mode"] == "planner_and_executor_feedback_loop"
    assert prefs["skill_library_phase52"]["rollout_mode"] == "retrieve_and_rank"
    assert prefs["learning_driven_planner_phase53"]["mode"] == "rank_only"
    assert prefs["state_sufficiency_phase54"]["rollout_mode"] == "advisory"
    assert prefs["observation_fabric_phase55"]["capture_policy"]["repeated_capture_count"] == 2
    assert prefs["multi_view_world_model"]["enabled"] is True


def test_runtime_preferences_respect_user_overrides_deeply() -> None:
    prefs = build_runtime_user_preferences(
        {
            "planner_policy_learning": {"enabled": False},
            "observation_fabric_phase55": {
                "capture_policy": {
                    "repeated_capture_count": 1,
                },
            },
        },
    )
    assert prefs["planner_policy_learning"]["enabled"] is False
    assert prefs["planner_policy_learning"]["rollout_mode"] == "planner_and_executor_feedback_loop"
    assert prefs["observation_fabric_phase55"]["capture_policy"]["repeated_capture_count"] == 1
    assert prefs["observation_fabric_phase55"]["capture_policy"]["repeated_capture_strategy"] == "bounded"
