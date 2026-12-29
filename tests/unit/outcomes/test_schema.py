"""Tests for outcome schema."""

import pytest
from datetime import datetime
from aria.core.outcomes.schema import (
    OutcomeStatus, StatusSource, StatusHistoryEntry, MatchingDataSnapshot,
    TimelineData, FeedbackData, ApplicationOutcome, create_outcome,
)


class TestOutcomeStatus:
    def test_all_11_statuses(self):
        assert len(OutcomeStatus) == 11

    def test_is_success(self):
        assert OutcomeStatus.INTERVIEW_PHONE.is_success()
        assert OutcomeStatus.OFFER.is_success()
        assert OutcomeStatus.OFFER_ACCEPTED.is_success()
        assert not OutcomeStatus.APPLIED.is_success()
        assert not OutcomeStatus.REJECTED_AUTO.is_success()

    def test_is_terminal(self):
        assert OutcomeStatus.REJECTED_AUTO.is_terminal()
        assert OutcomeStatus.NO_REPLY.is_terminal()
        assert OutcomeStatus.OFFER_ACCEPTED.is_terminal()
        assert OutcomeStatus.WITHDRAWN.is_terminal()
        assert not OutcomeStatus.APPLIED.is_terminal()
        assert not OutcomeStatus.INTERVIEW_PHONE.is_terminal()

    def test_is_interview(self):
        assert OutcomeStatus.INTERVIEW_PHONE.is_interview()
        assert OutcomeStatus.INTERVIEW_TECHNICAL.is_interview()
        assert OutcomeStatus.INTERVIEW_ONSITE.is_interview()
        assert not OutcomeStatus.OFFER.is_interview()

    def test_is_offer(self):
        assert OutcomeStatus.OFFER.is_offer()
        assert OutcomeStatus.OFFER_ACCEPTED.is_offer()
        assert OutcomeStatus.OFFER_DECLINED.is_offer()
        assert not OutcomeStatus.INTERVIEW_PHONE.is_offer()


class TestCreateOutcome:
    def test_basic_creation(self):
        outcome = create_outcome("app_123")
        assert outcome.outcome_id.startswith("outcome_")
        assert outcome.application_id == "app_123"
        assert outcome.status == OutcomeStatus.APPLIED
        assert len(outcome.status_history) == 1
        assert outcome.timeline is not None
        assert outcome.timeline.applied_at is not None

    def test_with_matching_data(self):
        outcome = create_outcome("app_456", matching_score=85.0, matching_label="strong", company_name="Google", job_title="SWE")
        assert outcome.matching_data is not None
        assert outcome.matching_data.score_at_apply == 85.0
        assert outcome.matching_data.label_at_apply == "strong"
        assert outcome.company_name == "Google"

    def test_with_platform(self):
        outcome = create_outcome("app_789", platform="linkedin")
        assert outcome.platform == "linkedin"


class TestApplicationOutcome:
    def test_update_status(self):
        outcome = create_outcome("app_1")
        outcome.update_status(OutcomeStatus.INTERVIEW_PHONE, StatusSource.EMAIL_PARSE, "Got email")
        assert outcome.status == OutcomeStatus.INTERVIEW_PHONE
        assert len(outcome.status_history) == 2
        assert outcome.status_history[-1].source == StatusSource.EMAIL_PARSE

    def test_timeline_updates_on_interview(self):
        outcome = create_outcome("app_2")
        outcome.update_status(OutcomeStatus.INTERVIEW_PHONE)
        assert outcome.timeline.first_response_at is not None
        assert outcome.timeline.interview_at is not None

    def test_timeline_updates_on_offer(self):
        outcome = create_outcome("app_3")
        outcome.update_status(OutcomeStatus.OFFER)
        assert outcome.timeline.offer_at is not None

    def test_timeline_updates_on_terminal(self):
        outcome = create_outcome("app_4")
        outcome.update_status(OutcomeStatus.REJECTED_HUMAN)
        assert outcome.timeline.resolved_at is not None

    def test_is_success(self):
        outcome = create_outcome("app_5")
        assert not outcome.is_success()
        outcome.update_status(OutcomeStatus.INTERVIEW_TECHNICAL)
        assert outcome.is_success()

    def test_is_resolved(self):
        outcome = create_outcome("app_6")
        assert not outcome.is_resolved()
        outcome.update_status(OutcomeStatus.NO_REPLY)
        assert outcome.is_resolved()

    def test_feedback_data(self):
        fb = FeedbackData(rejection_reason="no fit", difficulty_rating=3)
        assert fb.rejection_reason == "no fit"
        assert fb.difficulty_rating == 3


class TestMatchingDataSnapshot:
    def test_creation(self):
        md = MatchingDataSnapshot(score_at_apply=90.0, label_at_apply="strong", decision="apply", skills_score=0.9)
        assert md.score_at_apply == 90.0
        assert md.skills_score == 0.9


class TestTimelineData:
    def test_days_to_response(self):
        from datetime import timedelta
        t = TimelineData(applied_at=datetime(2026, 1, 1), first_response_at=datetime(2026, 1, 8))
        assert t.days_to_first_response() == 7

    def test_no_response(self):
        t = TimelineData(applied_at=datetime(2026, 1, 1))
        assert t.days_to_first_response() is None
