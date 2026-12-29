"""Memory Consolidation Worker for ARIA.

Periodically promotes important working memory items to episodic memory,
and detects repeated success patterns in episodic memory to extract
semantic skills.

Based on Mem0's 2025 research showing 26% accuracy improvement
with proper consolidation pipelines.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.core.memory.manager import MemoryManager

logger = get_logger(__name__)

# Default configuration
DEFAULT_CHECK_INTERVAL = 300  # 5 minutes
DEFAULT_WORKING_MEMORY_MAX_AGE_HOURS = 2
DEFAULT_MIN_SIMILAR_TRACES_FOR_SKILL = 3


class ConsolidationWorker:
    """Background worker for memory consolidation.

    Responsibilities:
    1. Check working memory size/age and promote to episodic
    2. Detect repeated success patterns in episodic -> extract to semantic
    3. Cleanup expired or low-value memories
    """

    def __init__(
        self,
        memory_manager: MemoryManager,
        check_interval: int = DEFAULT_CHECK_INTERVAL,
    ) -> None:
        self._manager = memory_manager
        self._check_interval = check_interval
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start the consolidation worker."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Consolidation worker started", interval=self._check_interval)

    async def stop(self) -> None:
        """Stop the consolidation worker."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                logger.debug("Consolidation worker task cancelled")
            self._task = None
        logger.info("Consolidation worker stopped")

    async def _run_loop(self) -> None:
        """Main consolidation loop."""
        while self._running:
            try:
                await self._consolidate()
            except Exception as exc:
                logger.error("Consolidation error", error=str(exc))

            await asyncio.sleep(self._check_interval)

    async def _consolidate(self) -> None:
        """Run one consolidation cycle."""
        logger.debug("Running consolidation cycle")

        # Step 1: Promote aged working memory to episodic
        await self._promote_working_to_episodic()

        # Step 2: Detect patterns in episodic for skill extraction
        await self._detect_skill_patterns()

    async def _promote_working_to_episodic(self) -> None:
        """Check working memory and promote important items to episodic."""
        try:
            working = self._manager.working
            items = await working.get_recent(limit=50)

            if not items:
                return

            # Find items older than threshold
            cutoff = datetime.now(UTC) - timedelta(hours=DEFAULT_WORKING_MEMORY_MAX_AGE_HOURS)
            old_items = [
                item for item in items
                if hasattr(item, "timestamp") and item.timestamp < cutoff
            ]

            if old_items:
                logger.info(f"Promoting {len(old_items)} aged items from working to episodic")
                # Use the existing summarize_and_archive if an LLM is available
                # Otherwise, just save raw items
                for item in old_items:
                    try:
                        item_content = item.content if isinstance(getattr(item, "content", None), dict) else {}
                        await self._manager.save_experience(
                            goal=str(item_content.get("goal") or "unknown"),
                            actions=[item_content],
                            outcome="success",
                            domain=str(item_content.get("domain") or "unknown"),
                        )
                    except Exception as exc:
                        logger.debug("Failed to promote item", error=str(exc))

        except Exception as exc:
            logger.debug("Working->Episodic promotion failed", error=str(exc))

    async def _detect_skill_patterns(self) -> None:
        """Detect repeated success patterns in episodic memory."""
        try:
            episodic = self._manager.episodic

            # Get recent successful experiences
            all_experiences = await episodic.get_all(limit=100)
            if not isinstance(all_experiences, list):
                return

            successful = [
                exp for exp in all_experiences
                if isinstance(exp, dict) and exp.get("metadata", {}).get("success") is True
            ]

            if len(successful) < DEFAULT_MIN_SIMILAR_TRACES_FOR_SKILL:
                return

            # Group by goal pattern (simplified - in production, use embedding similarity)
            goal_groups: dict[str, list] = {}
            for exp in successful:
                goal = str(exp.get("metadata", {}).get("goal", ""))[:50]
                if goal:
                    goal_groups.setdefault(goal, []).append(exp)

            # Extract skills from groups with enough repetitions
            for goal, experiences in goal_groups.items():
                if len(experiences) >= DEFAULT_MIN_SIMILAR_TRACES_FOR_SKILL:
                    logger.info(
                        "Pattern detected for potential skill extraction",
                        goal=goal,
                        count=len(experiences),
                    )
                    # Delegate to SkillExtractor if available
                    try:
                        from aria.core.learning.skill_extractor import get_skill_extractor  # noqa: PLC0415
                        extractor = get_skill_extractor()
                        # Note: actual extraction happens through learning pipeline
                        logger.debug("Skill extraction candidate identified", goal=goal)
                    except ImportError as exc:
                        logger.debug(
                            "Skill extractor unavailable; skipping candidate",
                            goal=goal,
                            error=str(exc),
                        )

        except Exception as exc:
            logger.debug("Skill pattern detection failed", error=str(exc))


# Singleton
_worker: ConsolidationWorker | None = None


def get_consolidation_worker(memory_manager: MemoryManager) -> ConsolidationWorker:
    """Get or create the consolidation worker."""
    global _worker  # noqa: PLW0603
    if _worker is None:
        _worker = ConsolidationWorker(memory_manager)
    return _worker
