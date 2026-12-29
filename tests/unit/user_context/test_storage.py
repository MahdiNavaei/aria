"""Tests for context storage."""

import pytest
from aria.core.user_context.storage import ContextStorage
from aria.core.user_context.schema import UserIdentity, UserProfile, UserPreferences, InteractionRecord


@pytest.fixture
def storage(tmp_path):
    return ContextStorage(str(tmp_path / "ctx"))


class TestIdentity:
    @pytest.mark.asyncio
    async def test_save_and_load(self, storage):
        identity = UserIdentity(user_id="u1", name="Ali")
        await storage.save_identity(identity)
        loaded = await storage.load_identity("u1")
        assert loaded is not None
        assert loaded.name == "Ali"

    @pytest.mark.asyncio
    async def test_load_nonexistent(self, storage):
        assert await storage.load_identity("nope") is None

    @pytest.mark.asyncio
    async def test_load_malformed_json_returns_none(self, storage):
        target = storage.identities_path / "bad.json"
        target.write_text("{oops", encoding="utf-8")
        assert await storage.load_identity("bad") is None


class TestProfile:
    @pytest.mark.asyncio
    async def test_save_and_load(self, storage):
        profile = UserProfile(profile_id="p1", user_id="u1", display_name="Ali Karimi")
        await storage.save_profile(profile)
        loaded = await storage.load_profile("u1")
        assert loaded is not None
        assert loaded.display_name == "Ali Karimi"


class TestPreferences:
    @pytest.mark.asyncio
    async def test_save_and_load(self, storage):
        prefs = UserPreferences.defaults("u1")
        prefs.auto_apply_threshold = 85
        await storage.save_preferences(prefs)
        loaded = await storage.load_preferences("u1")
        assert loaded is not None
        assert loaded.auto_apply_threshold == 85


class TestHistory:
    @pytest.mark.asyncio
    async def test_save_and_load_interaction(self, storage):
        record = InteractionRecord(
            interaction_id="int_001",
            user_id="u1",
            session_id="s1",
            user_input="Find me a job",
            system_response="Searching...",
            domain="job_apply",
            task_type="search",
            success=True,
        )
        await storage.save_interaction(record)
        loaded = await storage.load_interactions("u1", limit=10)
        assert len(loaded) == 1
        assert loaded[0].interaction_id == "int_001"

    @pytest.mark.asyncio
    async def test_load_empty(self, storage):
        assert await storage.load_interactions("nobody") == []

    @pytest.mark.asyncio
    async def test_cleanup_old(self, storage):
        record = InteractionRecord(
            interaction_id="int_old",
            user_id="u1",
            session_id="s1",
            user_input="old",
            system_response="old",
            domain="test",
            task_type="test",
            success=True,
        )
        await storage.save_interaction(record)
        # Files are recent so cleanup shouldn't delete
        deleted = await storage.cleanup_old_history("u1", retention_days=90)
        assert deleted == 0
