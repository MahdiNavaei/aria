"""Calibration utilities for matching thresholds."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from aria.config import get_settings
from aria.core.outcomes.analyzer import get_analyzer
from aria.core.outcomes.tracker import get_outcome_tracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _normalize_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


@dataclass
class CalibrationReport:
    current_threshold: int
    recommended_threshold: int | None
    sample_count: int
    interview_rate: float
    updated: bool
    rationale: str | None


def calibrate_thresholds() -> CalibrationReport:
    """Calibrate matching thresholds based on outcome history."""
    settings = get_settings()
    cfg = settings.matching.calibration
    if not cfg.enabled:
        return CalibrationReport(
            current_threshold=settings.matching.min_score_to_apply,
            recommended_threshold=None,
            sample_count=0,
            interview_rate=0.0,
            updated=False,
            rationale="Calibration disabled",
        )
    tracker = get_outcome_tracker()
    analyzer = get_analyzer()

    outcomes = list(tracker.list_all())
    cutoff = _utcnow_naive() - timedelta(days=cfg.update_interval_days * 4)
    recent = [o for o in outcomes if _normalize_naive_utc(o.created_at) >= cutoff and o.matching_data]

    sample_count = len(recent)
    if sample_count < cfg.min_samples:
        return CalibrationReport(
            current_threshold=settings.matching.min_score_to_apply,
            recommended_threshold=None,
            sample_count=sample_count,
            interview_rate=0.0,
            updated=False,
            rationale="Insufficient samples for calibration",
        )

    recommendation = analyzer.recommend_threshold(
        target_interview_rate=cfg.target_interview_rate,
        min_samples=cfg.min_samples,
        current_threshold=settings.matching.min_score_to_apply,
    )

    interview_outcomes = [o for o in recent if o.status.is_interview() or o.status.is_offer()]
    interview_rate = len(interview_outcomes) / sample_count if sample_count else 0.0

    if recommendation and recommendation.recommended_threshold != settings.matching.min_score_to_apply:
        logger.info(
            "Calibration suggests threshold change",
            current=settings.matching.min_score_to_apply,
            recommended=recommendation.recommended_threshold,
        )
        return CalibrationReport(
            current_threshold=settings.matching.min_score_to_apply,
            recommended_threshold=recommendation.recommended_threshold,
            sample_count=sample_count,
            interview_rate=interview_rate,
            updated=False,
            rationale=recommendation.rationale,
        )

    return CalibrationReport(
        current_threshold=settings.matching.min_score_to_apply,
        recommended_threshold=None,
        sample_count=sample_count,
        interview_rate=interview_rate,
        updated=False,
        rationale=recommendation.rationale if recommendation else None,
    )


__all__ = ["CalibrationReport", "calibrate_thresholds"]
