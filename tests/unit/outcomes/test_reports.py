"""Tests for report generator."""

import pytest
from aria.core.outcomes.tracker import OutcomeTracker
from aria.core.outcomes.analyzer import OutcomeAnalyzer
from aria.core.outcomes.reports import ReportGenerator
from aria.core.outcomes.schema import OutcomeStatus


@pytest.fixture
def tracker(tmp_path):
    return OutcomeTracker(storage_path=str(tmp_path / "outcomes"))


@pytest.fixture
def generator(tracker, tmp_path):
    analyzer = OutcomeAnalyzer(tracker)
    gen = ReportGenerator(analyzer)
    gen.output_path = tmp_path / "reports"
    gen.output_path.mkdir(parents=True, exist_ok=True)
    return gen


class TestWeeklyReport:
    def test_empty_text(self, generator):
        report = generator.generate_weekly_report(format="text")
        assert isinstance(report, str)
        assert report.startswith("=== ARIA Weekly Outcome Report ===")
        assert "Weekly" in report

    def test_empty_json(self, generator):
        report = generator.generate_weekly_report(format="json")
        assert isinstance(report, dict)
        assert report["report_type"] == "weekly"
        assert "funnel" in report

    def test_with_data(self, tracker, generator):
        for i in range(5):
            tracker.create(f"app_{i}")
        report = generator.generate_weekly_report(format="json")
        assert report["funnel"]["applications"] == 5


class TestMonthlyReport:
    def test_empty_text(self, generator):
        report = generator.generate_monthly_report(format="text")
        assert isinstance(report, str)
        assert report.startswith("=== ARIA Monthly Outcome Report ===")
        assert "Monthly" in report

    def test_empty_json(self, generator):
        report = generator.generate_monthly_report(format="json")
        assert isinstance(report, dict)
        assert report["report_type"] == "monthly"
        assert "weekly_trend" in report


class TestSaveReport:
    def test_save_text(self, generator):
        report = generator.generate_weekly_report(format="text")
        path = generator.save_report(report, "test_weekly")
        assert path.exists()
        assert path.suffix == ".txt"

    def test_save_json(self, generator):
        report = generator.generate_weekly_report(format="json")
        path = generator.save_report(report, "test_weekly", format="json")
        assert path.exists()
        assert path.suffix == ".json"
