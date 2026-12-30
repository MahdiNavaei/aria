"""Regression coverage for versioned memory identity, storage and retrieval."""
from pathlib import Path

import pytest

from aria.core.memory.episodic import EpisodicMemory
from aria.core.memory.mem0_results import scoped_retrieval
from aria.core.memory.scope import MemoryScope
from aria.core.memory.semantic import SemanticMemory


class V2Mem0:
    def __init__(self):
        self.items = []
        self.calls = []
        self.owner = "qa-owner"

    def add(self, messages, *, user_id, metadata):
        self.calls.append(("add", user_id, metadata))
        return {"results": [{"id": "test-id"}]}

    def search(self, query, *, filters, top_k):
        self.calls.append(("search", filters, top_k))
        return {"results": self.items}

    def get_all(self, *, filters, top_k):
        self.calls.append(("all", filters, top_k))
        return {"results": self.items}

    def get(self, memory_id):
        return {"id": memory_id, "user_id": self.owner}

    def update(self, memory_id, *, text):
        self.calls.append(("update", memory_id, text))


def test_scope_v2_is_lossless_and_separates_legacy():
    names = ["a/b", "a?b", "a_b", "a%2Fb", "a:b", "a%3Ab", "الف"]
    scopes = [MemoryScope.create(tenant_id="t", user_id=name, run_id="r") for name in names]
    assert len({scope.scoped_user_id("episodic") for scope in scopes}) == len(names)
    assert len({scope.scoped_session_id() for scope in scopes}) == len(names)
    assert all(scope.scoped_user_id("semantic").startswith("v2:") for scope in scopes)
    assert scopes[0].metadata()["user_id"] == names[0]
    assert scopes[0].scoped_user_id("semantic") != MemoryScope.create(
        tenant_id="t", user_id=names[0], run_id="r2"
    ).scoped_user_id("episodic")


@pytest.mark.parametrize("bad", ["", " ", " padded ", "x\x00y", "x\ny", "a" * 257])
def test_invalid_identity_does_not_fall_back_to_shared_default(bad):
    with pytest.raises(ValueError):
        MemoryScope.create(tenant_id="t", user_id=bad, run_id="r")


@pytest.mark.asyncio
async def test_semantic_scopes_isolated_and_legacy_not_read(tmp_path, monkeypatch):
    monkeypatch.setenv("ARIA_ENV", "test")
    client = V2Mem0()
    first = SemanticMemory(tmp_path, client, scope_id="a/b")
    second = SemanticMemory(tmp_path, client, scope_id="a?b")
    legacy = tmp_path / "scoped" / "a_b" / "skills"
    legacy.mkdir(parents=True)
    (legacy / "demo.json").write_text('{"legacy":true}')
    assert await second.get_skill("demo") is None
    await first.add_skill("demo", {"owner": "first"}, "test")
    await second.add_skill("demo", {"owner": "second"}, "test")
    assert await first.get_skill("demo") == {"owner": "first"}
    assert await second.get_skill("demo") == {"owner": "second"}
    assert client.calls[0][1] != client.calls[1][1]
    assert (legacy / "demo.json").read_text() == '{"legacy":true}'


@pytest.mark.asyncio
@pytest.mark.parametrize("category", ["skill", "policy", "uiref"])
@pytest.mark.parametrize("bad", ["../outside", "/absolute", "C:\\bad", "a/b", "..", "NUL", "a\x00b", "x" * 252])
async def test_artifacts_reject_unsafe_names(tmp_path, monkeypatch, category, bad):
    monkeypatch.setenv("ARIA_ENV", "test")
    client = V2Mem0()
    mem = SemanticMemory(tmp_path, client, scope_id="qa")
    with pytest.raises(ValueError):
        await getattr(mem, f"add_{category}")(bad, {"data": True}, "sample")
    with pytest.raises(ValueError):
        await getattr(mem, f"get_{category}")(bad)
    assert not client.calls
    assert not list(tmp_path.rglob("*.json"))


@pytest.mark.asyncio
@pytest.mark.parametrize("category", ["skill", "policy", "uiref"])
async def test_artifact_symlinks_rejected_on_write_and_read(tmp_path, monkeypatch, category):
    monkeypatch.setenv("ARIA_ENV", "test")
    root = tmp_path / "root"
    client = V2Mem0()
    mem = SemanticMemory(root, client, scope_id="qa")
    outside = tmp_path / "outside.json"
    outside.write_text('{"untouched":true}')
    path = mem._category_path({"skill":"skills","policy":"policies","uiref":"uirefs"}[category]) / "linked.json"
    path.symlink_to(outside)
    with pytest.raises(ValueError):
        await getattr(mem, f"add_{category}")("linked", {"data": True}, "sample")
    with pytest.raises(ValueError):
        await getattr(mem, f"get_{category}")("linked")
    assert outside.read_text() == '{"untouched":true}'
    assert not client.calls


@pytest.mark.asyncio
async def test_semantic_v2_search_filters_and_ignores_invalid_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("ARIA_ENV", "test")
    client = V2Mem0()
    mem = SemanticMemory(tmp_path, client, scope_id="qa")
    await mem.add_skill("demo.one", {"step": 1}, "sample")
    scope = client.calls[0][1]
    client.items = [
        {"user_id": "foreign", "metadata": {"type": "skill", "skill_id": "demo.one"}},
        "bad", {"metadata": None}, {"metadata": {"type": "skill"}},
        {"metadata": {"type": "skill", "skill_id": "../bad"}},
        {"user_id": scope, "metadata": {"type": "skill", "skill_id": "demo.one"}, "score": .9},
    ]
    assert (await mem.find_skills("query", limit=20))[0]["definition"] == {"step": 1}
    assert client.calls[-1] == ("search", {"user_id": scope}, 20)
    client.items = [
        {"user_id": scope, "metadata": {"type":"knowledge", "domain":"demo"}},
        {"metadata": {"type":"skill", "domain":"demo"}},
    ]
    assert len(await mem.search_knowledge("query", domain="demo")) == 1


@pytest.mark.asyncio
async def test_episodic_v2_retrieval_and_owner_check():
    client = V2Mem0()
    client.items = [
        {"id":"a", "user_id":"qa-owner", "metadata":{"domain":"demo"}},
        {"id":"b", "user_id":"foreign", "metadata":{"domain":"demo"}},
        {"metadata":None},
    ]
    mem = EpisodicMemory("qa-owner", client)
    assert [item["id"] for item in await mem.recall_similar("test", filters={"domain":"demo"})] == ["a"]
    assert [item["id"] for item in await mem.get_all()] == ["a"]
    assert client.calls[0] == ("search", {"user_id":"qa-owner"}, 5)
    assert client.calls[1] == ("all", {"user_id":"qa-owner"}, 100)
    client.owner = "foreign"
    with pytest.raises(PermissionError):
        await mem.update_experience("b", {"outcome":"success"})
    client.owner = "qa-owner"
    with pytest.raises(ValueError):
        await mem.update_experience("a", {"user_id":"foreign"})
    await mem.update_experience("a", {"outcome":"success"})
    assert client.calls[-1] == ("update", "a", '{"outcome": "success"}')


def test_unknown_retrieval_contract_never_calls_unfiltered_provider():
    def unchecked(query, limit):
        raise AssertionError("unscoped provider called")
    with pytest.raises(TypeError):
        scoped_retrieval(unchecked, "query", user_id="qa", limit=5)
