"""Tests for UserContextManager."""

import pytest
from aria.core.user_context.manager import UserContextManager, ContextNotLoadedError
from aria.core.user_context.storage import ContextStorage
from aria.core.user_context.schema import UserProfile, Skill, SkillLevel, Experience


@pytest.fixture
def storage(tmp_path):
    return ContextStorage(str(tmp_path / "ctx"))


@pytest.fixture
def manager(storage):
    return UserContextManager("test_user", storage=storage)


class TestLoadSave:
    @pytest.mark.asyncio
    async def test_load_creates_identity(self, manager):
        await manager.load()
        assert manager.is_loaded
        assert manager.identity.user_id == "test_user"

    @pytest.mark.asyncio
    async def test_identity_not_loaded_error(self, manager):
        with pytest.raises(ContextNotLoadedError):
            _ = manager.identity

    @pytest.mark.asyncio
    async def test_save_and_reload(self, storage):
        m1 = UserContextManager("u1", storage=storage)
        await m1.load()
        await m1.update_identity(name="Ali Karimi", email="ali@test.com")
        await m1.save()

        m2 = UserContextManager("u1", storage=storage)
        await m2.load()
        assert m2.identity.name == "Ali Karimi"


class TestProfile:
    @pytest.mark.asyncio
    async def test_set_profile(self, manager):
        await manager.load()
        profile = UserProfile(
            profile_id="p1", user_id="test_user",
            display_name="Ali",
            skills=[Skill(name="Python", level=SkillLevel.EXPERT)],
            experience=[Experience(company="Google", title="SWE", start_date="2020-01")],
        )
        await manager.set_profile(profile)
        assert manager.profile is not None
        assert manager.profile.display_name == "Ali"

    @pytest.mark.asyncio
    async def test_update_profile(self, manager):
        await manager.load()
        profile = UserProfile(profile_id="p1", user_id="test_user", display_name="Ali")
        await manager.set_profile(profile)
        await manager.update_profile(headline="Senior SWE")
        assert manager.profile.headline == "Senior SWE"


class TestPreferences:
    @pytest.mark.asyncio
    async def test_default_preferences(self, manager):
        await manager.load()
        prefs = manager.preferences
        assert prefs.language.value == "fa"

    @pytest.mark.asyncio
    async def test_update_preference(self, manager):
        await manager.load()
        await manager.update_preference("auto_apply_threshold", 85)
        assert manager.preferences.auto_apply_threshold == 85

    @pytest.mark.asyncio
    async def test_domain_preference(self, manager):
        await manager.load()
        await manager.set_domain_preference("job_apply", "max_per_day", 5)
        assert manager.get_domain_preference("job_apply", "max_per_day") == 5


class TestSession:
    @pytest.mark.asyncio
    async def test_start_session(self, manager):
        await manager.load()
        sess = manager.start_session("job_apply")
        assert sess.session_id.startswith("sess_")
        assert sess.current_domain == "job_apply"

    @pytest.mark.asyncio
    async def test_end_session(self, manager):
        await manager.load()
        manager.start_session()
        manager.end_session()
        assert manager.session is None

    @pytest.mark.asyncio
    async def test_get_or_create(self, manager):
        await manager.load()
        s1 = manager.get_or_create_session("test")
        s2 = manager.get_or_create_session("test")
        assert s1.session_id == s2.session_id


class TestHistory:
    @pytest.mark.asyncio
    async def test_record_interaction(self, manager):
        await manager.load()
        record = await manager.record_interaction("Find job", "Searching...", "job_apply", "search", True)
        assert record.interaction_id.startswith("int_")
        assert manager.session.interactions_count == 1


class TestContextForPrompt:
    @pytest.mark.asyncio
    async def test_basic_context(self, manager):
        await manager.load()
        ctx = manager.get_context_for_prompt()
        assert "user" in ctx
        assert "preferences" in ctx
        assert ctx["preferences"]["language"] == "fa"

    @pytest.mark.asyncio
    async def test_with_profile(self, manager):
        await manager.load()
        profile = UserProfile(
            profile_id="p1", user_id="test_user",
            display_name="Ali",
            headline="SWE at Google",
            skills=[Skill(name="Python", level=SkillLevel.EXPERT)],
        )
        await manager.set_profile(profile)
        ctx = manager.get_context_for_prompt()
        assert "profile" in ctx
        assert ctx["profile"]["headline"] == "SWE at Google"


class TestResumeText:
    @pytest.mark.asyncio
    async def test_no_profile(self, manager):
        await manager.load()
        assert manager.get_resume_text() is None

    @pytest.mark.asyncio
    async def test_with_profile(self, manager):
        await manager.load()
        profile = UserProfile(
            profile_id="p1", user_id="test_user",
            display_name="Ali Karimi",
            headline="Senior SWE",
            skills=[Skill(name="Python")],
            experience=[Experience(company="Google", title="SWE", start_date="2020-01")],
        )
        await manager.set_profile(profile)
        text = manager.get_resume_text()
        assert "Ali Karimi" in text
        assert "Python" in text
