"""Tests for FeedbackCollector."""

import pytest
from aria.core.user_context.feedback_collector import FeedbackCollector, FeedbackEntry
from aria.core.user_context.storage import ContextStorage


@pytest.fixture
def storage(tmp_path):
    import aria.core.user_context.storage as mod
    mod._storage = None
    s = ContextStorage(str(tmp_path / "ctx"))
    mod._storage = s
    yield s
    mod._storage = None


@pytest.fixture
def collector(storage):
    return FeedbackCollector("u1")


class TestExplicitFeedback:
    @pytest.mark.asyncio
    async def test_collect_rating(self, collector):
        entry = await collector.collect(rating=5, text="Great!", category="praise", domain="job_apply")
        assert entry.feedback_id.startswith("fb_")
        assert entry.rating == 5
        assert entry.text == "Great!"

    @pytest.mark.asyncio
    async def test_collect_and_retrieve(self, collector):
        await collector.collect(rating=4)
        await collector.collect(rating=3)
        recent = await collector.get_recent_feedback(limit=10)
        assert len(recent) == 2

    @pytest.mark.asyncio
    async def test_average_rating(self, collector):
        await collector.collect(rating=5, domain="job_apply")
        await collector.collect(rating=3, domain="job_apply")
        await collector.collect(rating=4, domain="job_apply")
        avg = await collector.get_average_rating()
        assert avg == 4.0

    @pytest.mark.asyncio
    async def test_average_by_domain(self, collector):
        await collector.collect(rating=5, domain="job_apply")
        await collector.collect(rating=2, domain="browsing")
        avg = await collector.get_average_rating(domain="job_apply")
        assert avg == 5.0

    @pytest.mark.asyncio
    async def test_no_ratings(self, collector):
        assert await collector.get_average_rating() is None


class TestImplicitFeedback:
    def test_detect_correction(self, collector):
        signals = collector.detect_implicit_feedback("No, that's not what I meant")
        assert signals["is_correction"] is True

    def test_detect_persian_correction(self, collector):
        signals = collector.detect_implicit_feedback("نه اشتباه گرفتی")
        assert signals["is_correction"] is True

    def test_detect_retry(self, collector):
        signals = collector.detect_implicit_feedback("Try again please")
        assert signals["is_retry"] is True

    def test_positive_sentiment(self, collector):
        signals = collector.detect_implicit_feedback("Thanks, that's great!")
        assert signals["sentiment"] == "positive"

    def test_negative_sentiment(self, collector):
        signals = collector.detect_implicit_feedback("This is terrible and broken")
        assert signals["sentiment"] == "negative"

    def test_neutral_sentiment(self, collector):
        signals = collector.detect_implicit_feedback("Show me more jobs")
        assert signals["sentiment"] == "neutral"

    def test_persian_positive(self, collector):
        signals = collector.detect_implicit_feedback("ممنون عالی بود")
        assert signals["sentiment"] == "positive"
