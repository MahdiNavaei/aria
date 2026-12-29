"""
Outcome Analyzer for ARIA.

Provides funnel metrics, score effectiveness, feature importance, and calibration.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from aria.core.outcomes.schema import ApplicationOutcome, OutcomeStatus
from aria.core.outcomes.tracker import OutcomeTracker, get_outcome_tracker

logger = logging.getLogger(__name__)


@dataclass
class FunnelMetrics:
    total_applications: int = 0
    with_response: int = 0
    with_interview: int = 0
    with_offer: int = 0
    with_acceptance: int = 0

    @property
    def response_rate(self) -> float:
        return self.with_response / self.total_applications if self.total_applications > 0 else 0

    @property
    def interview_rate(self) -> float:
        return self.with_interview / self.total_applications if self.total_applications > 0 else 0

    @property
    def offer_rate(self) -> float:
        return self.with_offer / self.total_applications if self.total_applications > 0 else 0

    @property
    def acceptance_rate(self) -> float:
        return self.with_acceptance / self.total_applications if self.total_applications > 0 else 0


@dataclass
class ScoreBucket:
    range_label: str
    min_score: int
    max_score: int
    applied: int = 0
    interview: int = 0
    offer: int = 0

    @property
    def interview_rate(self) -> float:
        return self.interview / self.applied if self.applied > 0 else 0

    @property
    def offer_rate(self) -> float:
        return self.offer / self.applied if self.applied > 0 else 0


@dataclass
class CalibrationRecommendation:
    current_threshold: int
    recommended_threshold: int
    rationale: str
    confidence: float


class OutcomeAnalyzer:
    """Analyzes application outcomes for insights."""

    def __init__(self, tracker: OutcomeTracker | None = None) -> None:
        self.tracker = tracker or get_outcome_tracker()

    def analyze_funnel(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> FunnelMetrics:
        metrics = FunnelMetrics()
        if start_date:
            outcomes = list(self.tracker.list_by_date_range(start_date, end_date))
        else:
            outcomes = list(self.tracker.list_all())

        for outcome in outcomes:
            metrics.total_applications += 1
            if outcome.status not in {OutcomeStatus.APPLIED, OutcomeStatus.NO_REPLY}:
                metrics.with_response += 1
            if outcome.status.is_interview() or outcome.status.is_offer():
                metrics.with_interview += 1
            if outcome.status.is_offer():
                metrics.with_offer += 1
            if outcome.status == OutcomeStatus.OFFER_ACCEPTED:
                metrics.with_acceptance += 1
        return metrics

    def analyze_score_effectiveness(
        self,
        buckets: list[tuple[int, int]] | None = None,
    ) -> list[ScoreBucket]:
        if buckets is None:
            buckets = [(90, 100), (80, 89), (75, 79), (60, 74)]
        score_buckets = [ScoreBucket(f"{mn}-{mx}", mn, mx) for mn, mx in buckets]

        for outcome in self.tracker.list_all():
            if not outcome.matching_data:
                continue
            score = outcome.matching_data.score_at_apply
            for bucket in score_buckets:
                if bucket.min_score <= score <= bucket.max_score:
                    bucket.applied += 1
                    if outcome.status.is_interview() or outcome.status.is_offer():
                        bucket.interview += 1
                    if outcome.status.is_offer():
                        bucket.offer += 1
                    break
        return score_buckets

    def recommend_threshold(
        self,
        target_interview_rate: float = 0.30,
        min_samples: int = 10,
        current_threshold: int = 70,
    ) -> CalibrationRecommendation | None:
        buckets = self.analyze_score_effectiveness()
        total = sum(b.applied for b in buckets)
        if total < min_samples:
            return None
        recommended = current_threshold
        for bucket in sorted(buckets, key=lambda b: b.min_score, reverse=True):
            if bucket.applied < 5:
                continue
            if bucket.interview_rate >= target_interview_rate:
                recommended = bucket.min_score
        confidence = min(1.0, total / 100)
        if recommended != current_threshold:
            if recommended > current_threshold:
                rationale = f"Scores below {recommended} have <{target_interview_rate*100:.0f}% interview rate"
            else:
                rationale = f"Scores as low as {recommended} still achieve >{target_interview_rate*100:.0f}% interview rate"
        else:
            rationale = "Current threshold appears optimal"
        return CalibrationRecommendation(current_threshold, recommended, rationale, confidence)

    def analyze_feature_importance(self) -> dict[str, Any]:
        features: dict[str, dict[str, list[float]]] = {
            "skills_score": {"success": [], "failure": []},
            "experience_score": {"success": [], "failure": []},
            "education_score": {"success": [], "failure": []},
            "domain_score": {"success": [], "failure": []},
        }
        for outcome in self.tracker.list_all():
            if not outcome.matching_data:
                continue
            cat = "success" if outcome.is_success() else "failure"
            md = outcome.matching_data
            if md.skills_score is not None:
                features["skills_score"][cat].append(md.skills_score)
            if md.experience_score is not None:
                features["experience_score"][cat].append(md.experience_score)
            if md.education_score is not None:
                features["education_score"][cat].append(md.education_score)
            if md.domain_score is not None:
                features["domain_score"][cat].append(md.domain_score)

        analysis: dict[str, dict[str, Any]] = {}
        for feature, data in features.items():
            if data["success"] and data["failure"]:
                s_avg = sum(data["success"]) / len(data["success"])
                f_avg = sum(data["failure"]) / len(data["failure"])
                analysis[feature] = {
                    "success_avg": round(s_avg, 2),
                    "failure_avg": round(f_avg, 2),
                    "difference": round(s_avg - f_avg, 2),
                    "sample_size": len(data["success"]) + len(data["failure"]),
                }
        ranked = sorted(analysis.items(), key=lambda x: abs(x[1]["difference"]), reverse=True) if analysis else []
        return {
            "features": analysis,
            "most_predictive": ranked[0][0] if ranked else None,
            "least_predictive": ranked[-1][0] if ranked else None,
        }

    def compare_periods(
        self,
        p1_start: datetime, p1_end: datetime,
        p2_start: datetime, p2_end: datetime,
    ) -> dict[str, Any]:
        f1 = self.analyze_funnel(p1_start, p1_end)
        f2 = self.analyze_funnel(p2_start, p2_end)

        def pct(old: float, new: float) -> float:
            return ((new - old) / old * 100) if old else 0

        return {
            "period1": {"applications": f1.total_applications, "interview_rate": f1.interview_rate},
            "period2": {"applications": f2.total_applications, "interview_rate": f2.interview_rate},
            "changes": {
                "applications_change_pct": pct(f1.total_applications, f2.total_applications),
                "interview_rate_change_pct": pct(f1.interview_rate, f2.interview_rate),
            },
        }


def get_analyzer() -> OutcomeAnalyzer:
    return OutcomeAnalyzer()
