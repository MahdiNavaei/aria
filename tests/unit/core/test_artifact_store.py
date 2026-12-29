"""Tests for the content-addressed artifact store."""

from __future__ import annotations

import pytest

from aria.core.artifacts.store import (
    ArtifactMetadata,
    ArtifactStatus,
    ArtifactStore,
    ArtifactType,
)


@pytest.fixture()
def store(tmp_path):
    return ArtifactStore(base_path=str(tmp_path / "artifacts"))


@pytest.mark.asyncio
async def test_store_and_load(store: ArtifactStore) -> None:
    content = {"name": "test_skill", "steps": [{"action": "click"}]}
    meta = await store.store(
        artifact_type=ArtifactType.SKILL,
        artifact_id="skill.test",
        content=content,
        semantic_name="test skill",
        domain="job_apply",
    )
    assert meta.artifact_id == "skill.test"
    assert meta.content_hash
    assert meta.status == ArtifactStatus.LEARNED
    assert meta.version == 1

    result = await store.load("skill.test")
    assert result is not None
    loaded_content, loaded_meta = result
    assert loaded_content["name"] == "test_skill"
    assert loaded_meta.content_hash == meta.content_hash


@pytest.mark.asyncio
async def test_store_version_increments(store: ArtifactStore) -> None:
    content_v1 = {"name": "v1"}
    content_v2 = {"name": "v2"}
    m1 = await store.store(ArtifactType.POLICY, "pol.test", content_v1, "test policy")
    assert m1.version == 1
    m2 = await store.store(ArtifactType.POLICY, "pol.test", content_v2, "test policy")
    assert m2.version == 2


@pytest.mark.asyncio
async def test_promote_valid(store: ArtifactStore) -> None:
    await store.store(ArtifactType.SKILL, "sk.promo", {"a": 1}, "promo")
    assert await store.promote("sk.promo", ArtifactStatus.VALIDATED) is True
    meta = store._index["sk.promo"]
    assert meta.status == ArtifactStatus.VALIDATED


@pytest.mark.asyncio
async def test_promote_invalid(store: ArtifactStore) -> None:
    await store.store(ArtifactType.SKILL, "sk.bad", {"a": 1}, "bad")
    # learned -> stable is not valid (must go through validated)
    assert await store.promote("sk.bad", ArtifactStatus.STABLE) is False


@pytest.mark.asyncio
async def test_record_use(store: ArtifactStore) -> None:
    await store.store(ArtifactType.SKILL, "sk.use", {"a": 1}, "use")
    for _ in range(5):
        await store.record_use("sk.use", success=True)
    meta = store._index["sk.use"]
    assert meta.use_count == 5
    assert meta.success_count == 5
    # Auto-promotion: 5 uses, 100% success -> VALIDATED
    assert meta.status == ArtifactStatus.VALIDATED


@pytest.mark.asyncio
async def test_record_use_no_auto_promote_below_threshold(store: ArtifactStore) -> None:
    await store.store(ArtifactType.SKILL, "sk.low", {"a": 1}, "low")
    for _ in range(3):
        await store.record_use("sk.low", success=True)
    for _ in range(3):
        await store.record_use("sk.low", success=False)
    meta = store._index["sk.low"]
    assert meta.status == ArtifactStatus.LEARNED  # 50% success is not enough


@pytest.mark.asyncio
async def test_verify_integrity(store: ArtifactStore) -> None:
    await store.store(ArtifactType.SKILL, "sk.int", {"data": "hello"}, "integrity")
    assert await store.verify_integrity("sk.int") is True


def test_compute_hash_deterministic(store: ArtifactStore) -> None:
    h1 = store.compute_hash({"b": 2, "a": 1})
    h2 = store.compute_hash({"a": 1, "b": 2})
    assert h1 == h2  # sort_keys=True
