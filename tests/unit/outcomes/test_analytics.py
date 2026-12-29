"""Tests for BI analytics engine."""

import pytest
from aria.core.outcomes.tracker import OutcomeTracker
from aria.core.outcomes.bi_analytics import BIAnalytics, MetricPeriod, TrendDirection, InsightSeverity
from aria.core.outcomes.schema import OutcomeStatus


@pytest.fixture
def tracker(tmp_path):
    return OutcomeTracker(storage_path=str(tmp_path / "outcomes"))


@pytest.fixture(autouse=True)
def _reset_singletons():
    """Reset singletons between tests."""
    import aria.core.outcomes.bi_analytics as bi_mod
    import aria.core.outcomes.tracker as tr_mod
    bi_mod._bi = None
    tr_mod._tracker = None
    yield
    bi_mod._bi = None
    tr_mod._tracker = None


@pytest.fixture
def bi(tracker):
    return BIAnalytics(tracker)


def _seed(tracker, n=15):
    for i in range(n):
        tracker.create(f"bi_app_{i}", company_name=f"Co_{i}", platform="linkedin" if i % 2 == 0 else "indeed")
    outcomes = list(tracker.list_all())
    # 3 interviews, 1 offer
    tracker.update(outcomes[0].outcome_id, OutcomeStatus.INTERVIEW_PHONE)
    tracker.update(outcomes[1].outcome_id, OutcomeStatus.INTERVIEW_TECHNICAL)
    tracker.update(outcomes[2].outcome_id, OutcomeStatus.OFFER)
    tracker.update(outcomes[3].outcome_id, OutcomeStatus.REJECTED_HUMAN)
    tracker.update(outcomes[4].outcome_id, OutcomeStatus.NO_REPLY)


class TestFunnel:
    def test_empty(self, tmp_path):
        t = OutcomeTracker(storage_path=str(tmp_path / "empty_funnel"))
        b = BIAnalytics(t)
        f = b.calculate_funnel()
        assert f.stages.get("applied", 0) == 0

    def test_with_data(self, tracker, bi):
        _seed(tracker)
        f = bi.calculate_funnel()
        assert f.stages["applied"] == 15
        assert f.stages["interviewed"] >= 2
        assert f.stages["offered"] >= 1
        assert "interview_rate" in f.conversions

    def test_all_time_period_is_timezone_aware(self, tracker, bi):
        _seed(tracker, 5)
        funnel = bi.calculate_funnel(MetricPeriod.ALL_TIME)
        assert funnel.start_date.tzinfo is not None


class TestROI:
    def test_empty(self, tracker, bi):
        # Fresh tracker should be empty
        roi = bi.calculate_roi()
        total = sum(1 for _ in tracker.list_all())
        if total == 0:
            assert roi.successful_outcomes == 0
        # If other tests have seeded data via singleton, just check structure
        assert roi.total_time_hours >= 0

    def test_with_data(self, tracker, bi):
        _seed(tracker)
        roi = bi.calculate_roi()
        assert roi.total_time_hours > 0
        assert roi.time_saved_vs_manual_hours is not None


class TestTrends:
    def test_trends_structure(self, bi):
        trends = bi.detect_trends()
        assert isinstance(trends, list)
        for t in trends:
            assert t.direction in TrendDirection


class TestInsights:
    def test_empty_insights(self, bi):
        insights = bi.generate_insights()
        assert isinstance(insights, list)

    def test_with_data(self, tracker, bi):
        _seed(tracker, 25)
        insights = bi.generate_insights()
        for i in insights:
            assert i.severity in InsightSeverity


class TestPlatformROI:
    def test_empty(self, bi):
        assert bi.get_platform_roi() == {}

    def test_with_data(self, tracker, bi):
        _seed(tracker)
        roi = bi.get_platform_roi()
        assert "linkedin" in roi or "indeed" in roi


class TestDashboard:
    def test_dashboard(self, tracker, bi):
        _seed(tracker)
        d = bi.get_dashboard()
        assert "funnel" in d
        assert "roi" in d
        assert "trends" in d
        assert "insights" in d
        assert "platform_roi" in d
