"""Phase 50 multi-view world model registry and exports (additive)."""

from __future__ import annotations

from aria.world_model.cross_view_engine import (
    augment_hierarchical_planning_with_cross_view,
    simulate_cross_view,
)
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

__all__ = [
    "MultiViewWorldModel",
    "MultiViewWorldModelConfig",
    "load_multi_view_world_model_config",
    "simulate_cross_view",
    "augment_hierarchical_planning_with_cross_view",
    "aggregate_cross_view_score",
    "degrade_to_local_view",
    "use_single_view_simulation",
    "rank_cross_view_candidates",
]

