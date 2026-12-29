"""Tests for outcome tracker."""

import pytest
import tempfile
from datetime import UTC, datetime, timedelta
from aria.core.outcomes.tracker import OutcomeTracker
from aria.core.outcomes.schema import OutcomeStatus, StatusSource


@pytest.fixture
def tracker(tmp_path):
    return OutcomeTracker(storage_path=str(tmp_path / "outcomes"))


class TestOutcomeTracker:
    def test_create(self, tracker):
        outcome = tracker.create("app_1", company_name="Google", job_title="SWE")
        assert outcome.outcome_id.startswith("outcome_")
        assert outcome.company_name == "Google"
        assert tracker.count() == 1

    def test_get(self, tracker):
        created = tracker.create("app_2")
        fetched = tracker.get(created.outcome_id)
        assert fetched is not None
        assert fetched.outcome_id == created.outcome_id

    def test_get_nonexistent(self, tracker):
        assert tracker.get("nonexistent") is None

    def test_get_by_application(self, tracker):
        tracker.create("app_3", company_name="Meta")
        result = tracker.get_by_application("app_3")
        assert result is not None
        assert result.company_name == "Meta"

    def test_update_status(self, tracker):
        outcome = tracker.create("app_4")
        updated = tracker.update(outcome.outcome_id, OutcomeStatus.INTERVIEW_PHONE, StatusSource.EMAIL_PARSE, "Email detected")
        assert updated is not None
        assert updated.status == OutcomeStatus.INTERVIEW_PHONE

    def test_update_feedback(self, tracker):
        outcome = tracker.create("app_5")
        updated = tracker.update_feedback(outcome.outcome_id, user_notes="Great company", would_apply_again=True)
        assert updated is not None
        assert updated.feedback is not None
        assert updated.feedback.user_notes == "Great company"

    def test_delete(self, tracker):
        outcome = tracker.create("app_6")
        assert tracker.delete(outcome.outcome_id)
        assert tracker.get(outcome.outcome_id) is None
        assert tracker.count() == 0

    def test_delete_nonexistent(self, tracker):
        assert not tracker.delete("nonexistent")

    def test_list_all(self, tracker):
        tracker.create("app_7")
        tracker.create("app_8")
        tracker.create("app_9")
        assert len(list(tracker.list_all())) == 3

    def test_list_by_status(self, tracker):
        o1 = tracker.create("app_10")
        o2 = tracker.create("app_11")
        tracker.update(o1.outcome_id, OutcomeStatus.INTERVIEW_PHONE)
        applied = list(tracker.list_by_status(OutcomeStatus.APPLIED))
        assert len(applied) == 1
        interviews = list(tracker.list_by_status(OutcomeStatus.INTERVIEW_PHONE))
        assert len(interviews) == 1

    def test_list_by_company(self, tracker):
        tracker.create("app_12", company_name="Google Inc")
        tracker.create("app_13", company_name="Meta")
        results = list(tracker.list_by_company("Google"))
        assert len(results) == 1

    def test_list_pending(self, tracker):
        o1 = tracker.create("app_14")
        o2 = tracker.create("app_15")
        tracker.update(o2.outcome_id, OutcomeStatus.REJECTED_HUMAN)
        pending = list(tracker.list_pending())
        assert len(pending) == 1

    def test_list_successful(self, tracker):
        o1 = tracker.create("app_16")
        o2 = tracker.create("app_17")
        tracker.update(o1.outcome_id, OutcomeStatus.INTERVIEW_PHONE)
        successful = list(tracker.list_successful())
        assert len(successful) == 1

    def test_get_stats(self, tracker):
        tracker.create("app_18")
        o2 = tracker.create("app_19")
        tracker.update(o2.outcome_id, OutcomeStatus.INTERVIEW_PHONE)
        stats = tracker.get_stats()
        assert stats["total"] == 2
        assert stats["success_count"] == 1
        assert stats["success_rate"] == 0.5

    def test_check_no_reply(self, tracker):
        # Create an old outcome
        outcome = tracker.create("app_20")
        # Manually adjust timeline to be old
        o = tracker.get(outcome.outcome_id)
        o.timeline.applied_at = datetime.now(UTC) - timedelta(days=35)
        tracker._save(o)
        tracker.no_reply_days = 30
        updated = tracker.check_no_reply()
        assert len(updated) == 1

    def test_persistence(self, tmp_path):
        path = str(tmp_path / "persist")
        t1 = OutcomeTracker(storage_path=path)
        t1.create("app_21", company_name="Test Corp")
        # New tracker instance reads same data
        t2 = OutcomeTracker(storage_path=path)
        assert t2.count() == 1
        assert t2.get_by_application("app_21") is not None
