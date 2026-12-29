"""Tests for PreferenceLearner."""

import pytest
from aria.core.user_context.preference_learner import PreferenceLearner
from aria.core.user_context.storage import ContextStorage
from aria.core.user_context.schema import InteractionRecord


@pytest.fixture
def storage(tmp_path):
    import aria.core.user_context.storage as mod
    mod._storage = None
    s = ContextStorage(str(tmp_path / "ctx"))
    mod._storage = s
    yield s
    mod._storage = None


def _make_interaction(uid, sid, user_input, domain="job_apply", success=True):
    import uuid
    return InteractionRecord(
        interaction_id=f"int_{uuid.uuid4().hex[:8]}",
        user_id=uid,
        session_id=sid,
        user_input=user_input,
        system_response="OK",
        domain=domain,
        task_type="search",
        success=success,
    )


class TestAnalyzeAndSuggest:
    @pytest.mark.asyncio
    async def test_insufficient_data(self, storage):
        learner = PreferenceLearner("u1")
        result = await learner.analyze_and_suggest()
        assert result == {}

    @pytest.mark.asyncio
    async def test_detect_detail_preference(self, storage):
        learner = PreferenceLearner("u1")
        # Add 15 interactions, 5 asking for more detail
        for i in range(10):
            await storage.save_interaction(_make_interaction("u1", "s1", f"msg {i}"))
        for i in range(5):
            await storage.save_interaction(_make_interaction("u1", "s1", "more detail please"))
        result = await learner.analyze_and_suggest()
        assert result.get("response_style") == "detailed"

    @pytest.mark.asyncio
    async def test_detect_concise_preference(self, storage):
        learner = PreferenceLearner("u1")
        for i in range(10):
            await storage.save_interaction(_make_interaction("u1", "s1", f"msg {i}"))
        for i in range(5):
            await storage.save_interaction(_make_interaction("u1", "s1", "just the tldr"))
        result = await learner.analyze_and_suggest()
        assert result.get("response_style") == "concise"


class TestDomainPatterns:
    @pytest.mark.asyncio
    async def test_domain_stats(self, storage):
        learner = PreferenceLearner("u2")
        for i in range(8):
            await storage.save_interaction(_make_interaction("u2", "s1", "test", domain="job_apply", success=True))
        for i in range(4):
            await storage.save_interaction(_make_interaction("u2", "s1", "test", domain="browsing", success=False))
        result = await learner.analyze_and_suggest()
        dp = result.get("domain_preferences")
        assert dp is not None
        assert "job_apply" in dp
        assert dp["job_apply"]["total"] == 8
