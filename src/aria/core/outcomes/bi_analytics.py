"""
Business Intelligence and Analytics for ARIA.

Provides funnel analysis, ROI calculations, trend detection, and actionable insights.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.core.outcomes.schema import ApplicationOutcome, OutcomeStatus
from aria.core.outcomes.tracker import OutcomeTracker, get_outcome_tracker

logger = logging.getLogger(__name__)


class MetricPeriod(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ALL_TIME = "all_time"


class TrendDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


class FunnelStage(str, Enum):
    APPLIED = "applied"
    RESPONDED = "responded"
    INTERVIEWED = "interviewed"
    OFFERED = "offered"
    ACCEPTED = "accepted"


class FunnelMetrics(BaseModel):
    period: MetricPeriod
    start_date: datetime
    end_date: datetime
    stages: dict[str, int] = Field(default_factory=dict)
    conversions: dict[str, float] = Field(default_factory=dict)


class ROIMetrics(BaseModel):
    period: MetricPeriod
    total_time_hours: float = 0.0
    time_per_application_minutes: float = 0.0
    time_per_interview_hours: float = 0.0
    time_per_offer_hours: float = 0.0
    applications_per_hour: float = 0.0
    successful_outcomes: int = 0
    time_saved_vs_manual_hours: float | None = None
    comparison_to_industry: dict[str, float] = Field(default_factory=dict)


class TrendMetric(BaseModel):
    name: str
    current_value: float
    previous_value: float
    change_percent: float
    direction: TrendDirection
    period: MetricPeriod


class InsightSeverity(str, Enum):
    INFO = "info"
    SUGGESTION = "suggestion"
    WARNING = "warning"
    CRITICAL = "critical"


class Insight(BaseModel):
    insight_id: str
    title: str
    description: str
    severity: InsightSeverity
    metric_name: str
    metric_value: float
    benchmark_value: float | None = None
    suggested_action: str
    expected_impact: str | None = None
    category: str = "general"


class BIAnalytics:
    """Business Intelligence Analytics Engine."""

    BENCHMARKS = {
        "interview_rate": 0.10,
        "offer_rate": 0.30,
        "accept_rate": 0.80,
        "avg_time_to_response_days": 14,
        "avg_applications_per_week": 10,
        "manual_time_per_application_minutes": 20,
    }

    def __init__(self, tracker: OutcomeTracker | None = None) -> None:
        self._tracker = tracker or get_outcome_tracker()
        try:
            from aria.config.settings import get_settings
            cfg = get_settings().analytics.benchmarks
            self.BENCHMARKS["interview_rate"] = cfg.interview_rate
            self.BENCHMARKS["offer_rate"] = cfg.offer_rate
            self.BENCHMARKS["manual_time_per_application_minutes"] = cfg.manual_time_per_application_minutes
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load analytics benchmark overrides: %s", exc)

    def _period_start(self, end: datetime, period: MetricPeriod) -> datetime:
        if period == MetricPeriod.DAILY:
            return end - timedelta(days=1)
        if period == MetricPeriod.WEEKLY:
            return end - timedelta(weeks=1)
        if period == MetricPeriod.MONTHLY:
            return end - timedelta(days=30)
        if period == MetricPeriod.QUARTERLY:
            return end - timedelta(days=90)
        return datetime.min.replace(tzinfo=UTC)

    def _outcomes_in_range(self, start: datetime, end: datetime) -> list[ApplicationOutcome]:
        return list(self._tracker.list_by_date_range(start, end))

    def calculate_funnel(self, period: MetricPeriod = MetricPeriod.MONTHLY, start: datetime | None = None, end: datetime | None = None) -> FunnelMetrics:
        end = end or datetime.now(UTC)
        start = start or self._period_start(end, period)
        outcomes = self._outcomes_in_range(start, end)

        stages = {s.value: 0 for s in FunnelStage}
        for o in outcomes:
            stages[FunnelStage.APPLIED.value] += 1
            if o.status not in {OutcomeStatus.APPLIED, OutcomeStatus.NO_REPLY}:
                stages[FunnelStage.RESPONDED.value] += 1
            if o.status.is_interview() or o.status.is_offer():
                stages[FunnelStage.INTERVIEWED.value] += 1
            if o.status.is_offer():
                stages[FunnelStage.OFFERED.value] += 1
            if o.status == OutcomeStatus.OFFER_ACCEPTED:
                stages[FunnelStage.ACCEPTED.value] += 1

        conv: dict[str, float] = {}
        applied = stages[FunnelStage.APPLIED.value]
        if applied > 0:
            conv["response_rate"] = stages[FunnelStage.RESPONDED.value] / applied
            conv["interview_rate"] = stages[FunnelStage.INTERVIEWED.value] / applied
        interviewed = stages[FunnelStage.INTERVIEWED.value]
        if interviewed > 0:
            conv["offer_rate"] = stages[FunnelStage.OFFERED.value] / interviewed
        offered = stages[FunnelStage.OFFERED.value]
        if offered > 0:
            conv["accept_rate"] = stages[FunnelStage.ACCEPTED.value] / offered

        return FunnelMetrics(period=period, start_date=start, end_date=end, stages=stages, conversions=conv)

    def calculate_roi(self, period: MetricPeriod = MetricPeriod.MONTHLY) -> ROIMetrics:
        end = datetime.now(UTC)
        start = self._period_start(end, period)
        outcomes = self._outcomes_in_range(start, end)
        total = len(outcomes)
        successful = sum(1 for o in outcomes if o.status.is_offer())
        interviews = sum(1 for o in outcomes if o.status.is_interview() or o.status.is_offer())

        manual_mins = self.BENCHMARKS["manual_time_per_application_minutes"]
        est_hours = (total * 5) / 60  # 5 min per app with automation
        manual_hours = (total * manual_mins) / 60

        m = ROIMetrics(period=period, total_time_hours=est_hours, successful_outcomes=successful, time_saved_vs_manual_hours=manual_hours - est_hours)
        if total > 0:
            m.time_per_application_minutes = (est_hours * 60) / total
            m.applications_per_hour = total / max(est_hours, 0.1)
        if interviews > 0:
            m.time_per_interview_hours = est_hours / interviews
        if successful > 0:
            m.time_per_offer_hours = est_hours / successful

        funnel = self.calculate_funnel(period)
        ir = funnel.conversions.get("interview_rate", 0)
        if ir > 0:
            m.comparison_to_industry["interview_rate_vs_benchmark"] = ir / self.BENCHMARKS["interview_rate"]
        return m

    def detect_trends(self) -> list[TrendMetric]:
        current = self.calculate_funnel(MetricPeriod.WEEKLY)
        prev_end = current.start_date
        prev_start = self._period_start(prev_end, MetricPeriod.WEEKLY)
        previous = self.calculate_funnel(MetricPeriod.WEEKLY, prev_start, prev_end)

        pairs = [
            ("Applications", current.stages.get("applied", 0), previous.stages.get("applied", 0)),
            ("Interview Rate", current.conversions.get("interview_rate", 0) * 100, previous.conversions.get("interview_rate", 0) * 100),
            ("Response Rate", current.conversions.get("response_rate", 0) * 100, previous.conversions.get("response_rate", 0) * 100),
        ]
        trends = []
        for name, cur, prev in pairs:
            change = ((cur - prev) / prev * 100) if prev > 0 else (100 if cur > 0 else 0)
            direction = TrendDirection.UP if change > 5 else TrendDirection.DOWN if change < -5 else TrendDirection.STABLE
            trends.append(TrendMetric(name=name, current_value=cur, previous_value=prev, change_percent=round(change, 1), direction=direction, period=MetricPeriod.WEEKLY))
        return trends

    def generate_insights(self) -> list[Insight]:
        insights: list[Insight] = []
        funnel = self.calculate_funnel(MetricPeriod.MONTHLY)
        roi = self.calculate_roi(MetricPeriod.MONTHLY)
        trends = self.detect_trends()

        rr = funnel.conversions.get("response_rate", 0)
        if rr < 0.3:
            insights.append(Insight(insight_id="low_response_rate", title="Low Response Rate", description=f"Only {rr*100:.0f}% of applications got a response.", severity=InsightSeverity.WARNING, metric_name="response_rate", metric_value=rr, benchmark_value=0.5, suggested_action="Apply to more closely matched roles or improve ATS compatibility.", category="quality"))

        ir = funnel.conversions.get("interview_rate", 0)
        if ir > self.BENCHMARKS["interview_rate"] * 1.5:
            insights.append(Insight(insight_id="strong_interview_rate", title="Strong Interview Rate", description=f"Interview rate ({ir*100:.0f}%) is {ir/self.BENCHMARKS['interview_rate']:.1f}x above average!", severity=InsightSeverity.INFO, metric_name="interview_rate", metric_value=ir, benchmark_value=self.BENCHMARKS["interview_rate"], suggested_action="Your targeting is working well.", category="success"))

        applied = funnel.stages.get("applied", 0)
        interviewed = funnel.stages.get("interviewed", 0)
        if applied > 20 and interviewed < 2:
            insights.append(Insight(insight_id="high_volume_low_quality", title="High Volume, Low Results", description=f"Applied to {applied} jobs but only {interviewed} interviews.", severity=InsightSeverity.SUGGESTION, metric_name="interview_rate", metric_value=interviewed / applied if applied else 0, suggested_action="Focus on quality over quantity.", category="strategy"))

        if roi.time_saved_vs_manual_hours and roi.time_saved_vs_manual_hours > 5:
            insights.append(Insight(insight_id="time_savings", title="Time Savings with ARIA", description=f"ARIA saved ~{roi.time_saved_vs_manual_hours:.1f} hours!", severity=InsightSeverity.INFO, metric_name="time_saved_hours", metric_value=roi.time_saved_vs_manual_hours, suggested_action="Use saved time for interview prep.", category="efficiency"))

        for t in trends:
            if t.direction == TrendDirection.DOWN and t.change_percent < -20:
                insights.append(Insight(insight_id=f"declining_{t.name.lower().replace(' ','_')}", title=f"Declining {t.name}", description=f"{t.name} dropped {abs(t.change_percent):.0f}% vs last week.", severity=InsightSeverity.WARNING, metric_name=t.name, metric_value=t.current_value, benchmark_value=t.previous_value, suggested_action="Review recent changes.", category="trend"))
        return insights

    def get_platform_roi(self) -> dict[str, dict[str, Any]]:
        by_platform: dict[str, list[ApplicationOutcome]] = defaultdict(list)
        for o in self._tracker.list_all():
            by_platform[o.platform or "Unknown"].append(o)

        results: dict[str, dict[str, Any]] = {}
        for platform, outcomes in by_platform.items():
            total = len(outcomes)
            interviews = sum(1 for o in outcomes if o.status.is_interview() or o.status.is_offer())
            offers = sum(1 for o in outcomes if o.status.is_offer())
            results[platform] = {"total_applications": total, "interviews": interviews, "offers": offers, "interview_rate": interviews / total if total else 0, "offer_rate": offers / total if total else 0}
        return results

    def get_dashboard(self) -> dict[str, Any]:
        return {
            "funnel": self.calculate_funnel(MetricPeriod.MONTHLY).model_dump(),
            "roi": self.calculate_roi(MetricPeriod.MONTHLY).model_dump(),
            "trends": [t.model_dump() for t in self.detect_trends()],
            "insights": [i.model_dump() for i in self.generate_insights()],
            "platform_roi": self.get_platform_roi(),
            "generated_at": datetime.now(UTC).isoformat(),
        }


_bi: BIAnalytics | None = None


def get_bi_analytics() -> BIAnalytics:
    global _bi
    if _bi is None:
        _bi = BIAnalytics()
    return _bi
