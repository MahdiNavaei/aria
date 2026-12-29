"""
Application Outcome Schema for ARIA.

Tracks the status of job applications through their lifecycle:
applied -> interview -> offer -> accepted/declined

11 possible states with full history tracking.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class OutcomeStatus(str, Enum):
    """Application outcome states."""

    # Initial
    APPLIED = "applied"

    # Rejection states
    REJECTED_AUTO = "rejected_auto"
    REJECTED_HUMAN = "rejected_human"
    NO_REPLY = "no_reply"

    # Interview states
    INTERVIEW_PHONE = "interview_phone"
    INTERVIEW_TECHNICAL = "interview_technical"
    INTERVIEW_ONSITE = "interview_onsite"

    # Offer states
    OFFER = "offer"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_DECLINED = "offer_declined"

    # Other
    WITHDRAWN = "withdrawn"

    def is_success(self) -> bool:
        """Check if this status indicates success (interview+)."""
        return self in {
            OutcomeStatus.INTERVIEW_PHONE,
            OutcomeStatus.INTERVIEW_TECHNICAL,
            OutcomeStatus.INTERVIEW_ONSITE,
            OutcomeStatus.OFFER,
            OutcomeStatus.OFFER_ACCEPTED,
        }

    def is_terminal(self) -> bool:
        """Check if this is a terminal state."""
        return self in {
            OutcomeStatus.REJECTED_AUTO,
            OutcomeStatus.REJECTED_HUMAN,
            OutcomeStatus.NO_REPLY,
            OutcomeStatus.OFFER_ACCEPTED,
            OutcomeStatus.OFFER_DECLINED,
            OutcomeStatus.WITHDRAWN,
        }

    def is_interview(self) -> bool:
        """Check if this is an interview state."""
        return self in {
            OutcomeStatus.INTERVIEW_PHONE,
            OutcomeStatus.INTERVIEW_TECHNICAL,
            OutcomeStatus.INTERVIEW_ONSITE,
        }

    def is_offer(self) -> bool:
        """Check if this is an offer state."""
        return self in {
            OutcomeStatus.OFFER,
            OutcomeStatus.OFFER_ACCEPTED,
            OutcomeStatus.OFFER_DECLINED,
        }


class StatusSource(str, Enum):
    """Source of status update."""

    MANUAL = "manual"
    EMAIL_PARSE = "email_parse"
    CALENDAR = "calendar"
    INFERRED = "inferred"
    API = "api"


class StatusHistoryEntry(BaseModel):
    """Single entry in status history."""

    status: OutcomeStatus
    timestamp: datetime = Field(default_factory=_utcnow_naive)
    source: StatusSource = StatusSource.MANUAL
    notes: str | None = None
    metadata: dict[str, Any] | None = None


class MatchingDataSnapshot(BaseModel):
    """Snapshot of matching data at time of application."""

    score_at_apply: float = Field(ge=0, le=100)
    label_at_apply: str  # strong, good, moderate, weak
    evidence_ref: str | None = None
    decision: str  # apply, skip, review

    # Feature scores for analysis
    skills_score: float | None = None
    experience_score: float | None = None
    education_score: float | None = None
    domain_score: float | None = None


class TimelineData(BaseModel):
    """Timeline of key events."""

    applied_at: datetime
    first_response_at: datetime | None = None
    interview_at: datetime | None = None
    offer_at: datetime | None = None
    resolved_at: datetime | None = None

    def days_to_first_response(self) -> int | None:
        if self.first_response_at:
            return (self.first_response_at - self.applied_at).days
        return None

    def days_to_interview(self) -> int | None:
        if self.interview_at:
            return (self.interview_at - self.applied_at).days
        return None


class FeedbackData(BaseModel):
    """User feedback on the application."""

    rejection_reason: str | None = None
    user_notes: str | None = None
    would_apply_again: bool | None = None
    difficulty_rating: int | None = Field(None, ge=1, le=5)
    company_rating: int | None = Field(None, ge=1, le=5)


class ApplicationOutcome(BaseModel):
    """Complete application outcome record."""

    # Identity
    outcome_id: str
    application_id: str

    # References
    job_ref: str | None = None
    profile_ref: str | None = None
    job_url: str | None = None
    company_name: str | None = None
    job_title: str | None = None
    platform: str | None = None

    # Current status
    status: OutcomeStatus = OutcomeStatus.APPLIED

    # History
    status_history: list[StatusHistoryEntry] = Field(default_factory=list)

    # Matching snapshot
    matching_data: MatchingDataSnapshot | None = None

    # Timeline
    timeline: TimelineData | None = None

    # Feedback
    feedback: FeedbackData | None = None

    # Metadata
    created_at: datetime = Field(default_factory=_utcnow_naive)
    updated_at: datetime = Field(default_factory=_utcnow_naive)

    def update_status(
        self,
        new_status: OutcomeStatus,
        source: StatusSource = StatusSource.MANUAL,
        notes: str | None = None,
    ) -> None:
        """Update status and add to history."""
        self.status_history.append(
            StatusHistoryEntry(
                status=new_status,
                timestamp=_utcnow_naive(),
                source=source,
                notes=notes,
            )
        )
        self.status = new_status
        self.updated_at = _utcnow_naive()

        # Update timeline
        if self.timeline:
            now = _utcnow_naive()
            if new_status in {
                OutcomeStatus.REJECTED_AUTO,
                OutcomeStatus.REJECTED_HUMAN,
                OutcomeStatus.INTERVIEW_PHONE,
            } and not self.timeline.first_response_at:
                self.timeline.first_response_at = now

            if new_status.is_interview() and not self.timeline.interview_at:
                self.timeline.interview_at = now

            if new_status == OutcomeStatus.OFFER and not self.timeline.offer_at:
                self.timeline.offer_at = now

            if new_status.is_terminal() and not self.timeline.resolved_at:
                self.timeline.resolved_at = now

    def is_success(self) -> bool:
        return self.status.is_success()

    def is_resolved(self) -> bool:
        return self.status.is_terminal()


def create_outcome(
    application_id: str,
    job_url: str | None = None,
    company_name: str | None = None,
    job_title: str | None = None,
    platform: str | None = None,
    matching_score: float | None = None,
    matching_label: str | None = None,
    matching_decision: str = "apply",
) -> ApplicationOutcome:
    """Create new ApplicationOutcome."""
    now = _utcnow_naive()
    outcome_id = f"outcome_{now.strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}"

    matching_data = None
    if matching_score is not None:
        matching_data = MatchingDataSnapshot(
            score_at_apply=matching_score,
            label_at_apply=matching_label or "unknown",
            decision=matching_decision,
        )

    return ApplicationOutcome(
        outcome_id=outcome_id,
        application_id=application_id,
        job_url=job_url,
        company_name=company_name,
        job_title=job_title,
        platform=platform,
        status=OutcomeStatus.APPLIED,
        status_history=[
            StatusHistoryEntry(
                status=OutcomeStatus.APPLIED,
                timestamp=now,
                source=StatusSource.API,
            )
        ],
        matching_data=matching_data,
        timeline=TimelineData(applied_at=now),
        created_at=now,
        updated_at=now,
    )
