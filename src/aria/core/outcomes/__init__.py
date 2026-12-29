"""Outcome Tracking for ARIA - tracks job application results from apply to offer."""

from aria.core.outcomes.schema import (
    ApplicationOutcome,
    FeedbackData,
    MatchingDataSnapshot,
    OutcomeStatus,
    StatusHistoryEntry,
    StatusSource,
    TimelineData,
    create_outcome,
)

__all__ = [
    "ApplicationOutcome",
    "FeedbackData",
    "MatchingDataSnapshot",
    "OutcomeStatus",
    "StatusHistoryEntry",
    "StatusSource",
    "TimelineData",
    "create_outcome",
]
