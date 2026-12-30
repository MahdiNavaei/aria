"""Episodic memory implementation using Mem0."""

from __future__ import annotations

import asyncio
import inspect
import json
from datetime import UTC, datetime
from typing import Any

from mem0 import Memory

from aria.core.memory.mem0_config import build_mem0_runtime_config, require_mem0_local_assets
from aria.core.memory.mem0_results import scoped_retrieval
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class EpisodicMemory:
    """Store and recall past experiences with Mem0."""

    def __init__(self, user_id: str = "default", mem0_client: Memory | None = None) -> None:
        """Initialize episodic memory for a user."""
        if not isinstance(user_id, str) or not user_id or user_id != user_id.strip():
            raise ValueError("invalid_memory_user")
        self.user_id = user_id
        self._mem0: Memory | None = mem0_client

    def _build_mem0_config(self) -> dict[str, Any]:
        return build_mem0_runtime_config()

    def _get_mem0(self) -> Memory:
        if self._mem0 is None:
            require_mem0_local_assets()
            config = self._build_mem0_config()
            try:
                self._mem0 = Memory.from_config(config)
                logger.info("Mem0 client initialized", user_id=self.user_id)
            except Exception:
                logger.exception("Failed to initialize Mem0")
                raise
        return self._mem0

    async def add_experience(
        self,
        experience: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Store a new experience."""
        mem0 = self._get_mem0()
        payload = {
            **experience,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        result = await asyncio.to_thread(
            mem0.add,
            [{"role": "user", "content": payload_json}],
            user_id=self.user_id,
            metadata=metadata or {},
        )
        logger.debug("Experience stored", user_id=self.user_id)
        # Mem0 returns {"results": [{"id": "..."}]} or {"id": "..."} depending on version
        if isinstance(result, dict):
            if "results" in result and isinstance(result["results"], list):
                items = result["results"]
                return items[0].get("id", "") if items else ""
            return result.get("id", "")
        return ""

    async def recall_similar(
        self,
        query: str,
        limit: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Recall experiences similar to a query."""
        mem0 = self._get_mem0()
        results = await asyncio.to_thread(scoped_retrieval, mem0.search, query, user_id=self.user_id, limit=limit)

        if filters:
            results = [
                item
                for item in results
                if all(item.get("metadata", {}).get(k) == v for k, v in filters.items())
            ]

        logger.debug("Experiences recalled", query=query[:50], count=len(results))
        return results

    async def recall_for_goal(self, goal: str, domain: str | None = None) -> list[dict[str, Any]]:
        """Recall relevant experiences for a goal."""
        filters = {"domain": domain} if domain else None
        return await self.recall_similar(f"Previous attempts at: {goal}", limit=5, filters=filters)

    async def get_success_patterns(self, domain: str, limit: int = 10) -> list[dict[str, Any]]:
        """Get successful experiences for a domain."""
        return await self.recall_similar(
            f"Successful task completion in {domain}",
            limit=limit,
            filters={"outcome": "success", "domain": domain},
        )

    async def get_failure_patterns(self, domain: str, limit: int = 5) -> list[dict[str, Any]]:
        """Get failed experiences for a domain."""
        return await self.recall_similar(
            f"Failed attempts in {domain} and what went wrong",
            limit=limit,
            filters={"outcome": "failure", "domain": domain},
        )

    async def update_experience(self, memory_id: str, updates: dict[str, Any]) -> None:
        """Update an existing experience."""
        mem0 = self._get_mem0()
        existing = await asyncio.to_thread(mem0.get, memory_id)
        if not isinstance(existing, dict) or existing.get("user_id") != self.user_id:
            raise PermissionError("memory_not_owned")
        if {"user_id", "agent_id", "run_id", "actor_id"} & updates.keys():
            raise ValueError("immutable_memory_owner")
        payload = json.dumps(updates, ensure_ascii=False, sort_keys=True, default=str)
        parameters = inspect.signature(mem0.update).parameters
        if "text" in parameters:
            await asyncio.to_thread(mem0.update, memory_id, text=payload)
        elif "data" in parameters:
            await asyncio.to_thread(mem0.update, memory_id, data=payload)
        else:
            raise TypeError("unsupported_mem0_update_contract")

    async def get_all(self, limit: int = 100) -> list[dict[str, Any]]:
        """Get all experiences for user."""
        mem0 = self._get_mem0()
        return await asyncio.to_thread(scoped_retrieval, mem0.get_all, user_id=self.user_id, limit=limit)
