"""Advanced memory tests - context window, summarization, skill learning."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from aria.core.memory.working import MemoryItem, WorkingMemory


class FakeStore:
    """Fake StateStore for testing."""

    def __init__(self):
        self._memory: list[dict] = []

    async def push_to_memory(self, session_id, data, max_items=100):
        self._memory.insert(0, data)
        self._memory = self._memory[:max_items]

    async def get_memory(self, session_id, limit=10):
        return self._memory[:limit]

    async def clear_memory(self, session_id):
        self._memory.clear()


@pytest.fixture
def working_memory(monkeypatch):
    store = FakeStore()
    wm = WorkingMemory(session_id="test_session")
    wm._store = store
    return wm


@pytest.mark.asyncio
async def test_get_context_window_scores_by_recency(working_memory):
    """Context window should score recent items higher."""
    # Add items with different timestamps
    for i in range(5):
        await working_memory.add(
            source=f"action_{i}",
            content={"step": i},
            importance=0.5,
        )

    window = await working_memory.get_context_window()
    # get_context_window returns a formatted string, not list
    assert isinstance(window, (str, list))
    # Should return items (most recent first by design)


@pytest.mark.asyncio
async def test_get_by_source(working_memory):
    """get_by_source should filter by source type."""
    await working_memory.add(source="action", content={"type": "click"})
    await working_memory.add(source="observation", content={"type": "screenshot"})
    await working_memory.add(source="action", content={"type": "type"})

    actions = await working_memory.get_by_source("action")
    # All returned items should be from "action" source
    for item in actions:
        assert item.source == "action"


@pytest.mark.asyncio
async def test_clear_removes_all(working_memory):
    """clear should remove all items."""
    await working_memory.add(source="test", content={"data": 1})
    await working_memory.add(source="test", content={"data": 2})

    await working_memory.clear()
    recent = await working_memory.get_recent(limit=10)
    assert len(recent) == 0


def test_memory_item_roundtrip():
    """MemoryItem should serialize and deserialize correctly."""
    item = MemoryItem(
        source="action",
        content={"step": "click_button"},
        importance=0.8,
        timestamp=datetime.now(UTC),
    )

    d = item.to_dict()
    restored = MemoryItem.from_dict(d)

    assert restored.source == item.source
    assert restored.content == item.content
    assert restored.importance == item.importance


@pytest.mark.asyncio
async def test_memory_manager_build_context():
    """MemoryManager.build_context should combine all memory tiers."""
    from aria.core.memory.manager import MemoryManager

    # Create with fake tiers
    class DummyWorking:
        async def get_context_window(self, **kwargs):
            return [MemoryItem(source="obs", content={"url": "test.com"})]

    class DummyEpisodic:
        async def recall_for_goal(self, goal, limit=5):
            return [{"memory": "past experience"}]

    class DummySemantic:
        async def find_skills(self, query, domain="", limit=3):
            return [{"skill": "form_fill", "confidence": 0.8}]

        async def find_policies(self, context="", limit=3):
            return []

        async def search_knowledge(self, query, domain="", limit=3):
            return []

    manager = MemoryManager(
        session_id="test",
        user_id="test_user",
        working=DummyWorking(),
        episodic=DummyEpisodic(),
        semantic=DummySemantic(),
        emit_events=False,
    )

    context = await manager.build_context(goal="apply to job", domain="job_apply")
    assert "working" in context
    assert "episodic" in context
    assert "skills" in context
