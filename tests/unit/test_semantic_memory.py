import json
from pathlib import Path

import pytest

import aria.core.memory.semantic as semantic_module
from aria.core.memory.semantic import SemanticMemory


class FakeMem0:
    def __init__(self) -> None:
        self.add_calls: list[tuple] = []
        self.search_results: list[dict] = []

    def add(self, messages, user_id: str, metadata: dict):
        self.add_calls.append((messages, user_id, metadata))

    def search(self, query: str, user_id: str, limit: int = 5):
        return list(self.search_results[:limit])


@pytest.mark.asyncio
async def test_add_and_get_skill(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    mem0 = FakeMem0()
    memory = SemanticMemory(artifacts_dir=tmp_path, mem0_client=mem0)

    await memory.add_skill("demo.skill", {"steps": ["a", "b"]}, "demo skill")

    path = tmp_path / "skills" / "demo.skill.json"
    assert path.exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["steps"] == ["a", "b"]
    assert mem0.add_calls

    loaded = await memory.get_skill("demo.skill")
    assert loaded == {"steps": ["a", "b"]}


@pytest.mark.asyncio
async def test_find_skills_uses_mem0(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    mem0 = FakeMem0()
    memory = SemanticMemory(artifacts_dir=tmp_path, mem0_client=mem0)

    await memory.add_skill("domain.skill", {"steps": ["x"]}, "desc")
    mem0.search_results = [
        {"metadata": {"type": "skill", "skill_id": "domain.skill"}, "score": 0.88},
    ]

    results = await memory.find_skills("query", domain="domain", limit=3)

    assert results
    assert results[0]["skill_id"] == "domain.skill"
    assert results[0]["definition"]["steps"] == ["x"]


@pytest.mark.asyncio
async def test_add_and_get_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    mem0 = FakeMem0()
    memory = SemanticMemory(artifacts_dir=tmp_path, mem0_client=mem0)

    await memory.add_policy("policy.one", {"rule": "stay safe"}, "policy")
    loaded = await memory.get_policy("policy.one")

    assert loaded == {"rule": "stay safe"}


@pytest.mark.asyncio
async def test_find_policies_ignores_malformed_mem0_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    mem0 = FakeMem0()
    memory = SemanticMemory(artifacts_dir=tmp_path, mem0_client=mem0)

    await memory.add_policy("policy.valid", {"rule": "ok"}, "valid policy")
    mem0.search_results = [
        "malformed-entry",
        {"metadata": {"type": "policy", "policy_id": "policy.valid"}, "score": 0.91},
    ]

    results = await memory.find_policies("context", limit=5)

    assert len(results) == 1
    assert results[0]["policy_id"] == "policy.valid"


@pytest.mark.asyncio
async def test_find_skills_ignores_malformed_mem0_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    mem0 = FakeMem0()
    memory = SemanticMemory(artifacts_dir=tmp_path, mem0_client=mem0)

    await memory.add_skill("demo.skill", {"steps": ["a"]}, "demo")
    mem0.search_results = [
        "malformed-entry",
        {"metadata": {"type": "skill", "skill_id": "demo.skill"}, "score": 0.77},
    ]

    results = await memory.find_skills("query", limit=5)

    assert len(results) == 1
    assert results[0]["skill_id"] == "demo.skill"


def test_semantic_mem0_client_singleton_reused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ARIA_ENV", "test")
    created: list[object] = []
    monkeypatch.setattr(semantic_module, "require_mem0_local_assets", lambda: None)

    class _StubClient:
        pass

    def _fake_from_config(_config):  # noqa: ANN001
        client = _StubClient()
        created.append(client)
        return client

    monkeypatch.setattr(semantic_module.Memory, "from_config", staticmethod(_fake_from_config))
    monkeypatch.setattr(semantic_module, "_SEMANTIC_MEM0_CLIENT", None)

    one = SemanticMemory(artifacts_dir=tmp_path / "one")
    two = SemanticMemory(artifacts_dir=tmp_path / "two")

    assert one._get_mem0() is two._get_mem0()  # noqa: SLF001
    assert semantic_module.warmup_semantic_mem0_client() is True
    assert len(created) == 1
