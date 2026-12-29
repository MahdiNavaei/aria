"""Unified memory manager for ARIA."""

from __future__ import annotations

import json
from typing import Any

from aria.config import get_settings


def _normalize_retrieval_payloads(items: list[Any]) -> list[dict[str, Any]]:
    """Normalize retrieval payloads: str->json.loads, dict->ok, else->skip."""
    out: list[dict[str, Any]] = []
    for item in items or []:
        if isinstance(item, dict):
            out.append(item)
        elif isinstance(item, str):
            try:
                parsed = json.loads(item)
                if isinstance(parsed, dict):
                    out.append(parsed)
            except (json.JSONDecodeError, TypeError):
                pass
    return out
from aria.core.memory.context_assembler import ContextAssembler, ContextBudget
from aria.core.memory.episodic import EpisodicMemory
from aria.core.memory.semantic import SemanticMemory
from aria.core.memory.scope import MemoryScope
from aria.core.memory.working import WorkingMemory
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class MemoryManager:
    """Unified interface for working, episodic, and semantic memory tiers."""

    def __init__(  # noqa: PLR0913
        self,
        session_id: str,
        user_id: str = "default",
        *,
        tenant_id: str = "default",
        run_id: str | None = None,
        agent_id: str = "brain",
        working: WorkingMemory | None = None,
        episodic: EpisodicMemory | None = None,
        semantic: SemanticMemory | None = None,
        emit_events: bool = True,
    ) -> None:
        """Initialize memory manager with all tiers."""
        self.session_id = session_id
        self.user_id = user_id
        self.scope = MemoryScope.create(
            tenant_id=tenant_id,
            user_id=user_id,
            run_id=run_id or session_id,
            agent_id=agent_id,
        )
        self._emit_events = emit_events

        settings = get_settings().memory
        working_config = settings.tiers.working

        scoped_working_session = self.scope.scoped_session_id("working")
        episodic_user_scope = self.scope.scoped_user_id("episodic")
        semantic_scope = self.scope.scoped_user_id("semantic")
        self.working = working or WorkingMemory(scoped_working_session, max_items=working_config.max_items)
        self.episodic = episodic or EpisodicMemory(episodic_user_scope)
        self.semantic = semantic or SemanticMemory(scope_id=semantic_scope)
        self._context_assembler = ContextAssembler()

    async def build_context(self, goal: str, domain: str, max_tokens: int = 4000) -> dict[str, Any]:
        """Build a combined context for planning."""
        working_recent = ""
        episodic: list[dict[str, Any]] = []
        skills: list[dict[str, Any]] = []
        policies: list[dict[str, Any]] = []
        knowledge: list[dict[str, Any]] = []

        try:
            working_recent = await self.working.get_context_window(
                max_tokens=max_tokens // 4,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Working context build failed", session_id=self.session_id, error=str(exc))
            working_recent = ""

        try:
            episodic_raw = await self.episodic.recall_for_goal(goal, domain)
            episodic = _normalize_retrieval_payloads(episodic_raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Episodic recall failed", user_id=self.user_id, error=str(exc))
            episodic = []

        try:
            skills_raw = await self.semantic.find_skills(goal, domain, limit=3)
            skills = _normalize_retrieval_payloads(skills_raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Semantic skill lookup failed", error=str(exc))
            skills = []

        try:
            policies_raw = await self.semantic.find_policies(f"{domain}: {goal}", limit=3)
            policies = _normalize_retrieval_payloads(policies_raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Semantic policy lookup failed", error=str(exc))
            policies = []

        try:
            knowledge_raw = await self.semantic.search_knowledge(goal, domain=domain, limit=3)
            knowledge = _normalize_retrieval_payloads(knowledge_raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Semantic knowledge lookup failed", error=str(exc))
            knowledge = []

        token_budget = max(400, int(max_tokens))
        max_chars = token_budget * 4
        assembler = ContextAssembler(
            ContextBudget(
                max_total_chars=max_chars,
                goal_chars=max(300, max_chars // 10),
                constraints_chars=max(300, max_chars // 10),
                working_chars=max(600, max_chars // 4),
                episodic_chars=max(400, max_chars // 6),
                skills_chars=max(300, max_chars // 8),
                policies_chars=max(300, max_chars // 8),
                knowledge_chars=max(400, max_chars // 6),
            ),
        )
        context = assembler.assemble(
            goal=goal,
            critical_constraints=self._critical_constraints(domain),
            working_recent=working_recent,
            episodic=episodic,
            skills=skills,
            policies=policies,
            knowledge=knowledge,
        )
        if len(working_recent) > 1200:
            context["working"]["summary"] = self._compress_text(working_recent, max_chars=700)
            context["working"]["compressed"] = True
        else:
            context["working"]["summary"] = working_recent
            context["working"]["compressed"] = False
        context["scope"] = self.scope.metadata()

        logger.debug(
            "Context built",
            working_len=len(context["working"]["recent"]),
            episodic_count=len(context["episodic"]),
            skills_count=len(context["skills"]),
        )

        return context

    async def record_observation(
        self,
        content: dict[str, Any],
        source: str,
        importance: float = 0.5,
    ) -> None:
        """Record an observation in working memory."""
        await self.working.add(content, source=source, importance=importance)

    async def record_action(
        self,
        action: dict[str, Any],
        result: dict[str, Any],
        *,
        success: bool,
    ) -> None:
        """Record an action outcome in working memory."""
        await self.working.add(
            {"action": action, "result": result, "success": success},
            source="hand",
            importance=0.8 if not success else 0.6,
        )

    async def record_human_input(self, input_type: str, content: dict[str, Any]) -> None:
        """Record human input in working memory."""
        await self.working.add(
            {"type": input_type, **content},
            source="human",
            importance=0.9,
        )

    async def save_experience(
        self,
        goal: str,
        actions: list[dict[str, Any]],
        outcome: str,
        domain: str,
    ) -> str:
        """Persist a completed task as an episodic memory."""
        summary = await self.working.get_context_window(max_tokens=2000)
        experience = {
            "goal": goal,
            "actions": actions,
            "outcome": outcome,
            "context_summary": summary,
        }

        memory_id = await self.episodic.add_experience(
            experience,
            metadata={"domain": domain, "outcome": outcome},
        )

        if self._emit_events:
            try:
                await EventEmitter.emit(
                    EventType.LEARNING_ARTIFACT,
                    {"memory_id": memory_id, "outcome": outcome, "domain": domain},
                )
            except RuntimeError as exc:
                logger.debug("Event context not initialized", error=str(exc))

        return memory_id

    async def get_skill_for_action(
        self,
        action: str,
        context: str,
        domain: str,
    ) -> dict[str, Any] | None:
        """Find the best skill for a given action."""
        skills = await self.semantic.find_skills(f"{action} in {context}", domain=domain, limit=1)
        return skills[0] if skills else None

    async def learn_skill(self, skill_id: str, skill_def: dict[str, Any], description: str) -> None:
        """Store a learned skill."""
        await self.semantic.add_skill(skill_id, skill_def, description)

    async def start_session(self, goal: str, domain: str) -> dict[str, Any]:
        """Initialize memory for a new session and preload context."""
        await self.working.add(
            {"goal": goal, "domain": domain, "status": "started"},
            source="brain",
            importance=1.0,
        )
        return await self.build_context(goal, domain)

    async def end_session(self, outcome: str, actions: list[dict[str, Any]]) -> None:
        """Archive session memory and clear working memory."""
        recent = await self.working.get_recent(limit=1)
        goal = recent[0].content.get("goal", "Unknown") if recent else "Unknown"
        domain = recent[0].content.get("domain", "unknown") if recent else "unknown"

        await self.save_experience(goal, actions, outcome, domain)
        await self.clear_run_memory()

        logger.info("Session ended", session_id=self.session_id, outcome=outcome)

    async def clear_run_memory(self) -> None:
        """Explicitly clear ephemeral run-scoped memory."""
        await self.working.clear()

    @staticmethod
    def _critical_constraints(domain: str) -> list[str]:
        constraints = [
            "Never execute irreversible actions without explicit user intent.",
            "Stop and ask for help when confidence is low.",
        ]
        domain_label = str(domain or "").strip().lower()
        if domain_label:
            constraints.append(f"Prefer domain-safe actions for: {domain_label}")
        return constraints

    @staticmethod
    def _compress_text(text: str, *, max_chars: int) -> str:
        raw = str(text or "").strip()
        if len(raw) <= max_chars:
            return raw
        if max_chars < 32:
            return raw[:max_chars]
        head = max(16, int(max_chars * 0.65))
        tail = max(8, max_chars - head - 3)
        return f"{raw[:head]}...{raw[-tail:]}"


def create_memory_manager(
    session_id: str,
    user_id: str = "default",
    *,
    tenant_id: str = "default",
    run_id: str | None = None,
    agent_id: str = "brain",
) -> MemoryManager:
    """Create a MemoryManager instance."""
    return MemoryManager(
        session_id=session_id,
        user_id=user_id,
        tenant_id=tenant_id,
        run_id=run_id,
        agent_id=agent_id,
    )
