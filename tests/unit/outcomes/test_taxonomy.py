"""Tests for outcome taxonomy."""

import pytest
from aria.core.outcomes.taxonomy import (
    OutcomeTaxonomyTracker, ActionRecord, OutputRecord, OutcomeRecord, ImpactRecord, OutcomeLayer,
)


@pytest.fixture
def tracker():
    return OutcomeTaxonomyTracker()


class TestActionRecord:
    def test_record(self, tracker):
        action = tracker.record_action("apply", "task_1", "browser.navigate", completed=True)
        assert action.action_id
        assert action.completed
        assert action.action_type == "apply"


class TestOutputRecord:
    def test_record(self, tracker):
        action = tracker.record_action("apply", "task_1", "browser.navigate", completed=True)
        output = tracker.record_output(action.action_id, "application_submitted", quantity=1, job_url="https://example.com")
        assert output.output_id
        assert output.action_id == action.action_id
        assert output.quantity == 1


class TestOutcomeRecord:
    def test_record(self, tracker):
        action = tracker.record_action("apply", "task_1", "browser.navigate", completed=True)
        output = tracker.record_output(action.action_id, "application_submitted")
        outcome = tracker.record_outcome([output.output_id], "interview", positive=True, company="Google")
        assert outcome.positive
        assert output.output_id in outcome.output_ids


class TestImpactRecord:
    def test_record(self, tracker):
        action = tracker.record_action("apply", "task_1", "browser.navigate", completed=True)
        output = tracker.record_output(action.action_id, "application_submitted")
        outcome = tracker.record_outcome([output.output_id], "offer_received", positive=True)
        impact = tracker.record_impact([outcome.outcome_id], "salary_increase", monetary_value=50000, significance="high")
        assert impact.monetary_value == 50000
        assert impact.significance == "high"


class TestValueSummary:
    def test_empty(self, tracker):
        s = tracker.get_value_summary()
        assert s["actions"]["total"] == 0
        assert s["outputs"]["total"] == 0

    def test_with_data(self, tracker):
        a = tracker.record_action("apply", "t1", "browser", completed=True)
        o = tracker.record_output(a.action_id, "submitted", quantity=3)
        oc = tracker.record_outcome([o.output_id], "interview", positive=True)
        tracker.record_impact([oc.outcome_id], "offer", monetary_value=100000, time_saved_minutes=120)

        s = tracker.get_value_summary()
        assert s["actions"]["total"] == 1
        assert s["actions"]["completed"] == 1
        assert s["outputs"]["total"] == 3
        assert s["outcomes"]["positive"] == 1
        assert s["impacts"]["monetary_value"] == 100000
        assert s["impacts"]["time_saved_hours"] == 2.0


class TestAttributionChain:
    def test_chain(self, tracker):
        a = tracker.record_action("apply", "t1", "browser", completed=True)
        o = tracker.record_output(a.action_id, "submitted")
        oc = tracker.record_outcome([o.output_id], "interview", positive=True)
        imp = tracker.record_impact([oc.outcome_id], "offer")

        chain = tracker.get_attribution_chain(imp.impact_id)
        assert chain["impact"] == imp.impact_id
        assert oc.outcome_id in chain["outcomes"]
        assert o.output_id in chain["outputs"]
        assert a.action_id in chain["actions"]

    def test_nonexistent(self, tracker):
        assert tracker.get_attribution_chain("nope") == {}
