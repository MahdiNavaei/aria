"""Tests for outcome analyzer."""

import pytest
from datetime import UTC, datetime, timedelta
from aria.core.outcomes.tracker import OutcomeTracker
from aria.core.outcomes.analyzer import OutcomeAnalyzer
from aria.core.outcomes.schema import OutcomeStatus


@pytest.fixture
def tracker(tmp_path):
    return OutcomeTracker(storage_path=str(tmp_path / "outcomes"))


@pytest.fixture
def analyzer(tracker):
    return OutcomeAnalyzer(tracker)


def _seed_data(tracker):
    """Create sample outcomes for analysis."""
    for i in range(10):
        o = tracker.create(f"app_{i}", company_name=f"Company_{i}", matching_score=60 + i * 4, matching_label="good")
    # Update some to different statuses
    outcomes = list(tracker.list_all())
    tracker.update(outcomes[0].outcome_id, OutcomeStatus.REJECTED_HUMAN)
    tracker.update(outcomes[1].outcome_id, OutcomeStatus.INTERVIEW_PHONE)
    tracker.update(outcomes[2].outcome_id, OutcomeStatus.INTERVIEW_TECHNICAL)
    tracker.update(outcomes[3].outcome_id, OutcomeStatus.OFFER)
    tracker.update(outcomes[4].outcome_id, OutcomeStatus.OFFER_ACCEPTED)
    tracker.update(outcomes[5].outcome_id, OutcomeStatus.NO_REPLY)
    return outcomes


class TestFunnel:
    def test_empty_funnel(self, analyzer):
        f = analyzer.analyze_funnel()
        assert f.total_applications == 0
        assert f.response_rate == 0

    def test_funnel_with_data(self, tracker, analyzer):
        _seed_data(tracker)
        f = analyzer.analyze_funnel()
        assert f.total_applications == 10
        assert f.with_response > 0
        assert f.with_interview > 0
        assert f.with_offer > 0
        assert f.with_acceptance > 0

    def test_funnel_rates(self, tracker, analyzer):
        _seed_data(tracker)
        f = analyzer.analyze_funnel()
        assert 0 <= f.response_rate <= 1
        assert 0 <= f.interview_rate <= 1
        assert 0 <= f.offer_rate <= 1


class TestScoreEffectiveness:
    def test_score_buckets(self, tracker, analyzer):
        _seed_data(tracker)
        buckets = analyzer.analyze_score_effectiveness()
        assert len(buckets) == 4
        total_applied = sum(b.applied for b in buckets)
        assert total_applied > 0


class TestCalibration:
    def test_no_data(self, analyzer):
        rec = analyzer.recommend_threshold()
        assert rec is None

    def test_with_data(self, tracker, analyzer):
        _seed_data(tracker)
        rec = analyzer.recommend_threshold(min_samples=5)
        assert rec is not None
        assert rec.confidence > 0


class TestFeatureImportance:
    def test_no_features(self, analyzer):
        result = analyzer.analyze_feature_importance()
        assert result["most_predictive"] is None

    def test_with_features(self, tracker, analyzer):
        # Create outcomes with feature scores
        for i in range(5):
            o = tracker.create(f"feat_{i}", matching_score=80)
            fetched = tracker.get(o.outcome_id)
            fetched.matching_data.skills_score = 0.8 + i * 0.02
            fetched.matching_data.experience_score = 0.5
            tracker._save(fetched)
            if i < 2:
                tracker.update(o.outcome_id, OutcomeStatus.INTERVIEW_PHONE)
        result = analyzer.analyze_feature_importance()
        # May or may not have results depending on success/failure split
        assert "features" in result


class TestComparePeriods:
    def test_compare(self, tracker, analyzer):
        now = datetime.now(UTC)
        result = analyzer.compare_periods(now - timedelta(days=14), now - timedelta(days=7), now - timedelta(days=7), now)
        assert "period1" in result
        assert "period2" in result
        assert "changes" in result
