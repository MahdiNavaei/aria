from __future__ import annotations

from datetime import UTC, datetime

import pytest

from aria.core.memory.context_assembler import ContextAssembler, ContextBudget
from aria.core.memory.manager import MemoryManager
from aria.core.memory.scope import MemoryScope
from aria.core.memory.working import MemoryItem


class _FakeStore:
    def __init__(self) -> None:
        self._memory: dict[str, list[dict]] = {}

    async def push_to_memory(self, session_id: str, item: dict, max_items: int = 100) -> None:
        bucket = self._memory.setdefault(session_id, [])
        bucket.insert(0, item)
        del bucket[max_items:]

    async def get_memory(self, session_id: str, limit: int = 10) -> list[dict]:
        return list(self._memory.get(session_id, [])[:limit])

    async def clear_memory(self, session_id: str) -> None:
        self._memory.pop(session_id, None)


class _FakeEpisodic:
    async def recall_for_goal(self, goal: str, domain: str | None = None) -> list[dict]:
        _ = goal, domain
        return []

    async def add_experience(self, experience: dict, metadata: dict | None = None) -> str:
        _ = experience, metadata
        return "mem-1"


class _FakeSemantic:
    async def find_skills(self, query: str, domain: str | None = None, limit: int = 5) -> list[dict]:
        _ = query, domain, limit
        return []

    async def find_policies(self, context: str, limit: int = 3) -> list[dict]:
        _ = context, limit
        return []

    async def search_knowledge(self, query: str, domain: str | None = None, limit: int = 5) -> list[dict]:
        _ = query, domain, limit
        return []


def test_context_assembler_enforces_total_budget() -> None:
    assembler = ContextAssembler(
        ContextBudget(
            max_total_chars=350,
            goal_chars=100,
            constraints_chars=80,
            working_chars=120,
            episodic_chars=100,
            skills_chars=80,
            policies_chars=80,
            knowledge_chars=100,
            max_list_items=10,
        ),
    )
    context = assembler.assemble(
        goal="x" * 300,
        critical_constraints=["y" * 200, "z" * 200],
        working_recent="w" * 400,
        episodic=[{"memory": "e" * 200}] * 5,
        skills=[{"skill_id": "s", "definition": {"text": "k" * 200}}] * 5,
        policies=[{"policy_id": "p", "definition": {"text": "m" * 200}}] * 5,
        knowledge=[{"topic": "n", "content": "q" * 200}] * 5,
    )

    assert context["_meta"]["assembled_chars"] <= 350


def test_memory_scope_keys_include_tenant_user_run() -> None:
    scope = MemoryScope.create(
        tenant_id="tenant-a",
        user_id="user-7",
        run_id="run-9",
        agent_id="planner",
    )
    key = scope.scoped_session_id("working")
    assert "tenant:tenant-a" in key
    assert "user:user-7" in key
    assert "run:run-9" in key
    assert "agent:planner" in key

    other = MemoryScope.create(
        tenant_id="tenant-b",
        user_id="user-7",
        run_id="run-9",
        agent_id="planner",
    )
    assert other.scoped_session_id("working") != key


def test_memory_item_serialization_is_json_safe_and_versioned() -> None:
    item = MemoryItem(content={"when": datetime(2026, 2, 18, tzinfo=UTC), "ok": True})
    payload = item.to_dict()
    assert payload["schema_version"] == 1
    assert isinstance(payload["content"]["when"], str)


@pytest.mark.asyncio
async def test_memory_isolation_across_run_and_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _FakeStore()
    async def _fake_get_store() -> _FakeStore:
        return store

    monkeypatch.setattr("aria.core.memory.working.get_state_store", _fake_get_store)

    mgr_a = MemoryManager(
        session_id="sess",
        user_id="user-1",
        tenant_id="tenant-1",
        run_id="run-a",
        agent_id="planner",
        episodic=_FakeEpisodic(),
        semantic=_FakeSemantic(),
        emit_events=False,
    )
    mgr_b = MemoryManager(
        session_id="sess",
        user_id="user-1",
        tenant_id="tenant-1",
        run_id="run-b",
        agent_id="executor",
        episodic=_FakeEpisodic(),
        semantic=_FakeSemantic(),
        emit_events=False,
    )

    await mgr_a.record_observation({"msg": "from-a"}, source="planner")
    await mgr_b.record_observation({"msg": "from-b"}, source="executor")

    recent_a = await mgr_a.working.get_recent(limit=5)
    recent_b = await mgr_b.working.get_recent(limit=5)

    assert recent_a and recent_a[0].content["msg"] == "from-a"
    assert recent_b and recent_b[0].content["msg"] == "from-b"
