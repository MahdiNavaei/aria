"""
Preference Learner for ARIA.

Learns user preferences from interaction patterns and feedback.
"""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from aria.core.user_context.storage import get_context_storage

logger = logging.getLogger(__name__)


class PreferenceLearner:
    """Learns preferences from user behavior."""

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self.storage = get_context_storage()

    async def analyze_and_suggest(self) -> dict[str, Any]:
        suggestions: dict[str, Any] = {}
        interactions = await self.storage.load_interactions(self.user_id, limit=100)
        if len(interactions) < 10:
            return suggestions
        suggestions["response_style"] = self._analyze_response_preference(interactions)
        suggestions["domain_preferences"] = self._analyze_domain_patterns(interactions)
        suggestions["auto_apply_threshold"] = self._analyze_score_threshold(interactions)
        return {k: v for k, v in suggestions.items() if v is not None}

    def _analyze_response_preference(self, interactions: list) -> str | None:
        detail_requests = 0
        concise_requests = 0
        for interaction in interactions:
            inp = interaction.user_input.lower()
            if any(p in inp for p in ["more detail", "explain more", "tell me more", "بیشتر توضیح", "جزئیات"]):
                detail_requests += 1
            elif any(p in inp for p in ["shorter", "brief", "just the", "tldr", "خلاصه", "کوتاه"]):
                concise_requests += 1
        if detail_requests > concise_requests + 3:
            return "detailed"
        if concise_requests > detail_requests + 3:
            return "concise"
        return None

    def _analyze_domain_patterns(self, interactions: list) -> dict | None:
        domain_stats: dict[str, dict[str, Any]] = {}
        for interaction in interactions:
            domain = interaction.domain
            if domain not in domain_stats:
                domain_stats[domain] = {"total": 0, "success": 0, "task_types": Counter()}
            domain_stats[domain]["total"] += 1
            if interaction.success:
                domain_stats[domain]["success"] += 1
            domain_stats[domain]["task_types"][interaction.task_type] += 1
        # Convert Counter to dict for serialization
        for d in domain_stats.values():
            d["task_types"] = dict(d["task_types"])
        return domain_stats if domain_stats else None

    def _analyze_score_threshold(self, interactions: list) -> int | None:
        return None  # Would integrate with outcome tracking

    async def apply_suggestions(self, suggestions: dict) -> list[str]:
        applied = []
        from aria.core.user_context.manager import get_user_context_manager
        manager = get_user_context_manager(self.user_id)
        if not manager.is_loaded:
            await manager.load()
        if suggestions.get("response_style"):
            await manager.update_preference("response_style", suggestions["response_style"])
            applied.append(f"response_style = {suggestions['response_style']}")
        if suggestions.get("auto_apply_threshold"):
            await manager.update_preference("auto_apply_threshold", suggestions["auto_apply_threshold"])
            applied.append(f"auto_apply_threshold = {suggestions['auto_apply_threshold']}")
        return applied


async def learn_preferences(user_id: str) -> dict:
    learner = PreferenceLearner(user_id)
    return await learner.analyze_and_suggest()
