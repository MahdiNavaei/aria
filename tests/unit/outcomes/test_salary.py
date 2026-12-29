"""Tests for salary service."""

import pytest
from aria.core.outcomes.salary import (
    LocalSalaryProvider, SalaryService, SalaryQuery, SalaryRange, MarketPosition,
)


@pytest.fixture
def provider(tmp_path):
    p = LocalSalaryProvider(data_path=tmp_path / "salary.json")
    p.load()
    return p


@pytest.fixture
def service(provider):
    return SalaryService(provider)


class TestLocalSalaryProvider:
    def test_load_creates_default(self, provider):
        assert provider._loaded
        assert len(provider._data) >= 10  # 10+ roles

    def test_get_salary_range(self, provider):
        q = SalaryQuery(role="software engineer", experience_years=5)
        r = provider.get_salary_range(q)
        assert r is not None
        assert r.p50 > 0
        assert r.p25 < r.p50 < r.p75

    def test_alias_matching(self, provider):
        q = SalaryQuery(role="developer", experience_years=3)
        r = provider.get_salary_range(q)
        assert r is not None

    def test_unknown_role(self, provider):
        q = SalaryQuery(role="underwater basket weaver")
        r = provider.get_salary_range(q)
        assert r is None

    def test_experience_curve(self, provider):
        q0 = SalaryQuery(role="software engineer", experience_years=0)
        q10 = SalaryQuery(role="software engineer", experience_years=10)
        r0 = provider.get_salary_range(q0)
        r10 = provider.get_salary_range(q10)
        assert r0 is not None and r10 is not None
        assert r10.p50 > r0.p50

    def test_location_multiplier(self, provider):
        q_sf = SalaryQuery(role="software engineer", location="San Francisco")
        q_remote = SalaryQuery(role="software engineer", location="Remote")
        r_sf = provider.get_salary_range(q_sf)
        r_remote = provider.get_salary_range(q_remote)
        assert r_sf.p50 > r_remote.p50

    def test_skills_premium(self, provider):
        premiums = provider.get_skills_premium(["Python", "Kubernetes", "Unknown"])
        assert "Python" in premiums
        assert "Kubernetes" in premiums
        assert "Unknown" not in premiums


class TestSalaryService:
    def test_evaluate_below_market(self, service):
        insight = service.evaluate_offer(60000, SalaryQuery(role="software engineer", experience_years=5))
        assert insight.your_position in {MarketPosition.WELL_BELOW, MarketPosition.BELOW}
        assert insight.position_percentile < 50

    def test_evaluate_above_market(self, service):
        insight = service.evaluate_offer(200000, SalaryQuery(role="software engineer", experience_years=10))
        assert insight.your_position in {MarketPosition.ABOVE, MarketPosition.WELL_ABOVE}
        assert insight.position_percentile > 50

    def test_suggest_target(self, service):
        target = service.suggest_target(SalaryQuery(role="data scientist", experience_years=5))
        assert target.p50 > 0

    def test_comparison_text(self, service):
        insight = service.evaluate_offer(100000, SalaryQuery(role="software engineer"))
        assert "$" in insight.comparison_text
        assert "market" in insight.comparison_text

    def test_negotiation_tips(self, service):
        insight = service.evaluate_offer(60000, SalaryQuery(role="software engineer", skills=["Python", "AWS"]))
        tips = insight.get_negotiation_tips()
        assert len(tips) > 0

    def test_unknown_role_fallback(self, service):
        insight = service.evaluate_offer(80000, SalaryQuery(role="alien technology researcher"))
        assert insight.range is not None  # Falls back to default

    def test_position_handles_flat_percentile_ranges(self, service):
        rng = SalaryRange(
            min=50000,
            max=100000,
            median=70000,
            p25=60000,
            p50=60000,
            p75=60000,
            p90=60000,
        )
        position, percentile = service._position(60000, rng)
        assert position in {
            MarketPosition.BELOW,
            MarketPosition.AT_MARKET,
            MarketPosition.ABOVE,
            MarketPosition.WELL_ABOVE,
        }
        assert 0 <= percentile <= 100

    def test_position_handles_zero_p25_without_division_error(self, service):
        rng = SalaryRange(
            min=0,
            max=100000,
            median=1000,
            p25=0,
            p50=0,
            p75=50000,
            p90=90000,
        )
        _, percentile = service._position(0, rng)
        assert 0 <= percentile <= 100


def test_illustrative_salary_data_does_not_claim_measured_statistics(service, provider):
    import json

    insight = service.evaluate_offer(60000, SalaryQuery(role="software engineer"))
    assert not insight.range.verified_market_data
    assert insight.range.provenance == "illustrative_heuristic"
    assert insight.sample_size is None
    assert insight.confidence is None
    assert insight.data_freshness is None
    assert insight.trend is None
    assert insight.trend_percent is None
    assert "not verified market data" in insight.comparison_text
    assert "Illustrative" in insight.range.format()
    assert json.loads(provider._path.read_text())["verified_market_data"] is False
