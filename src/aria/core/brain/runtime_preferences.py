"""Runtime user-preference defaults for Brain planning/learning modules.

These defaults are injected at task start so advanced planner/learning layers
are active by default for real runs, while still allowing caller overrides.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

_RUNTIME_FEATURE_DEFAULTS: dict[str, Any] = {
    "adaptive_model_based_planning": {
        "enabled": True,
        "mode": "active",
    },
    "hierarchical_long_horizon_planning": {
        "enabled": True,
        "mode": "active",
    },
    "planner_policy_learning": {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "planner_and_executor_feedback_loop",
        "diagnostics_mode": "compact",
    },
    "skill_library_phase52": {
        "enabled": True,
        "mode": "active",
        "rollout_mode": "retrieve_and_rank",
        "diagnostics_mode": "compact",
    },
    "learning_driven_planner_phase53": {
        "enabled": True,
        "mode": "rank_only",
        "diagnostics_mode": "compact",
    },
    "state_sufficiency_phase54": {
        "enabled": True,
        "rollout_mode": "advisory",
        "diagnostics_mode": "compact",
        "reassess_budget": 1,
    },
    "observation_fabric_phase55": {
        "enabled": True,
        "rollout_mode": "advisory",
        "capture_policy": {
            "enabled": True,
            "rollout_mode": "advisory",
            "diagnostics_mode": "compact",
            "repeated_capture_strategy": "bounded",
            "repeated_capture_count": 2,
        },
    },
    "multi_view_world_model": {
        "enabled": True,
        "mode": "advisory",
        "enable_planner_selection": True,
        "enable_executor_updates": True,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def build_runtime_user_preferences(user_preferences: dict[str, Any] | None) -> dict[str, Any]:
    """Build task-start user preferences with active runtime defaults.

    Caller-provided values always override defaults.
    """

    defaults = deepcopy(_RUNTIME_FEATURE_DEFAULTS)
    incoming = dict(user_preferences or {})
    return _deep_merge(defaults, incoming)

