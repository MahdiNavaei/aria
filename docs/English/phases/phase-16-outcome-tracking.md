---
title: "Phase 16: Outcome Tracking"
version: v1
date: "2026-02-04"
status: pending
priority: high
---

# Phase 16: Outcome Tracking

## 🎯 Phase Goal

Implement full **application outcome tracking** from apply to interview/offer/reject:
- **ApplicationOutcome Schema** with 11 states
- **OutcomeTracker** for managing outcomes
- **OutcomeAnalyzer** for funnel analysis
- **Email/Calendar Integration** for automatic detection
- **Calibration System** for threshold optimization
- **Reports** (Weekly/Monthly)

> 📊 **Importance:** Without this system we cannot calibrate matching or understand why some applications succeed.

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0-15 must be completed
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.plugins.job_apply import JobApplyPlugin; print('JobApply OK')"
python -c "from aria.adapters.redis import get_state_store; print('Redis OK')"
```

### Create Folder Structure

```bash
# Create outcome tracking directory
mkdir -p src/aria/core/outcomes
touch src/aria/core/outcomes/__init__.py
touch src/aria/core/outcomes/schema.py
touch src/aria/core/outcomes/tracker.py
touch src/aria/core/outcomes/analyzer.py
touch src/aria/core/outcomes/email_parser.py
touch src/aria/core/outcomes/calendar_integration.py
touch src/aria/core/outcomes/calibration.py
touch src/aria/core/outcomes/reports.py

# Data directory
mkdir -p data/outcomes
```

### Required Python packages

```bash
# Email parsing
pip install imapclient>=2.3.0
pip install email-validator>=2.1.0

# Calendar integration
pip install google-api-python-client>=2.100.0  # For Google Calendar
pip install icalendar>=5.0.0  # For .ics parsing

# Reports
pip install tabulate>=0.9.0
pip install jinja2>=3.1.0  # For report templates
```

### Environment Variables

```bash
# Add to .env
# Outcome Tracking
OUTCOME_STORAGE_PATH=data/outcomes
OUTCOME_NO_REPLY_DAYS=30

# Email Integration (optional)
EMAIL_IMAP_SERVER=imap.gmail.com
EMAIL_IMAP_PORT=993
EMAIL_ADDRESS=
EMAIL_PASSWORD=
EMAIL_CHECK_FOLDER=INBOX

# Calendar Integration (optional)
GOOGLE_CALENDAR_CREDENTIALS=config/google_calendar_credentials.json
```

### Required config files

```yaml
# config/outcome_tracking.yaml
outcome_tracking:
  enabled: true
  
  # Storage
  storage_path: ${OUTCOME_STORAGE_PATH:data/outcomes}
  
  # State transitions
  no_reply_after_days: ${OUTCOME_NO_REPLY_DAYS:30}
  
  # Email parsing
  email:
    enabled: false  # Enable when configured
    check_interval_hours: 6
    interview_keywords:
      - "schedule a call"
      - "phone screen"
      - "interview"
      - "speak with you"
      - "meet the team"
      - "next steps"
    rejection_keywords:
      - "unfortunately"
      - "not moving forward"
      - "decided to pursue"
      - "other candidates"
      - "not a fit"
      - "position has been filled"
  
  # Calendar integration
  calendar:
    enabled: false  # Enable when configured
    check_interval_hours: 1
    interview_keywords:
      - "interview"
      - "call"
      - "meeting"
  
  # Calibration
  calibration:
    min_samples: 50
    target_interview_rate: 0.30
    analysis_window_days: 90
  
  # Reports
  reports:
    weekly_enabled: true
    monthly_enabled: true
    output_path: data/outcomes/reports
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # from Phase 3
│   │   ├── memory/         # from Phase 2
│   │   └── outcomes/       # ← we create this
│   ├── plugins/
│   │   └── job_apply/      # from Phase 6
│   └── adapters/
│       └── redis/          # from Phase 1
├── config/
│   └── outcome_tracking.yaml  # ← we create this
├── data/
│   └── outcomes/           # ← we create this
└── .env
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **Outcome Tracking Spec** | 📖 Docs | Docs/Persian/outcome-tracking.md |
| **AIHawk** | 💡 Idea | Application tracking patterns |
| **imaplib/imapclient** | 📥 pip install | Email parsing |
| **Google Calendar API** | 📥 pip install | Calendar integration |

---

## Step ۱: ApplicationOutcome Schema

### Description
Define schema for storing each application status with 11 possible states.

### Tasks
1. OutcomeStatus enum
2. ApplicationOutcome Pydantic model
3. StatusHistory model
4. MatchingData model

### Codex Prompt

```
Create ApplicationOutcome Schema in src/aria/core/outcomes/schema.py:

Reference: Docs/Persian/outcome-tracking.md section 3

The schema tracks application outcomes from apply to offer/reject.

```python
"""
Application Outcome Schema for ARIA.

Tracks the status of job applications through their lifecycle:
applied → interview → offer → accepted/declined

11 possible states:
- applied: Initial state
- rejected_auto: ATS rejection
- rejected_human: Human rejection
- no_reply: No response after threshold
- interview_phone: Phone screen scheduled/completed
- interview_technical: Technical interview
- interview_onsite: On-site/final interview
- offer: Job offer received
- offer_accepted: Offer accepted
- offer_declined: Offer declined by candidate
- withdrawn: Application withdrawn by candidate
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class OutcomeStatus(str, Enum):
    """Application outcome states."""
    # Initial
    APPLIED = "applied"
    
    # Rejection states
    REJECTED_AUTO = "rejected_auto"      # ATS/automated rejection
    REJECTED_HUMAN = "rejected_human"    # Rejected by recruiter/hiring manager
    NO_REPLY = "no_reply"                # No response after threshold days
    
    # Interview states
    INTERVIEW_PHONE = "interview_phone"
    INTERVIEW_TECHNICAL = "interview_technical"
    INTERVIEW_ONSITE = "interview_onsite"
    
    # Offer states
    OFFER = "offer"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_DECLINED = "offer_declined"
    
    # Other
    WITHDRAWN = "withdrawn"              # Candidate withdrew
    
    def is_success(self) -> bool:
        """Check if this status indicates success."""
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
    timestamp: datetime = Field(default_factory=datetime.utcnow)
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
        """Calculate days from apply to first response."""
        if self.first_response_at:
            return (self.first_response_at - self.applied_at).days
        return None
    
    def days_to_interview(self) -> int | None:
        """Calculate days from apply to interview."""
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
    """
    Complete application outcome record.
    
    Tracks a job application from submission through final resolution.
    """
    # Identity
    outcome_id: str = Field(pattern=r"^outcome_[a-z0-9_]+$")
    application_id: str  # Links to execution trace
    
    # References
    job_ref: str | None = None
    profile_ref: str | None = None
    job_url: str | None = None
    company_name: str | None = None
    job_title: str | None = None
    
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    def update_status(
        self,
        new_status: OutcomeStatus,
        source: StatusSource = StatusSource.MANUAL,
        notes: str | None = None
    ) -> None:
        """
        Update status and add to history.
        
        Args:
            new_status: New status
            source: Source of update
            notes: Optional notes
        """
        # Add to history
        self.status_history.append(StatusHistoryEntry(
            status=new_status,
            timestamp=datetime.utcnow(),
            source=source,
            notes=notes
        ))
        
        # Update current status
        self.status = new_status
        self.updated_at = datetime.utcnow()
        
        # Update timeline
        if self.timeline:
            now = datetime.utcnow()
            
            if new_status in {
                OutcomeStatus.REJECTED_AUTO,
                OutcomeStatus.REJECTED_HUMAN,
                OutcomeStatus.INTERVIEW_PHONE,
            } and not self.timeline.first_response_at:
                self.timeline.first_response_at = now
            
            if new_status.value.startswith("interview") and not self.timeline.interview_at:
                self.timeline.interview_at = now
            
            if new_status == OutcomeStatus.OFFER and not self.timeline.offer_at:
                self.timeline.offer_at = now
            
            if new_status.is_terminal() and not self.timeline.resolved_at:
                self.timeline.resolved_at = now
    
    def is_success(self) -> bool:
        """Check if application resulted in success (interview+)."""
        return self.status.is_success()
    
    def is_resolved(self) -> bool:
        """Check if application has reached terminal state."""
        return self.status.is_terminal()


# Factory function
def create_outcome(
    application_id: str,
    job_url: str | None = None,
    company_name: str | None = None,
    job_title: str | None = None,
    matching_score: float | None = None,
    matching_label: str | None = None,
    matching_decision: str = "apply"
) -> ApplicationOutcome:
    """
    Create new ApplicationOutcome.
    
    Args:
        application_id: Execution trace ID
        job_url: Job posting URL
        company_name: Company name
        job_title: Job title
        matching_score: Match score at apply time
        matching_label: Match label (strong/good/moderate/weak)
        matching_decision: Decision made (apply/skip/review)
    
    Returns:
        New ApplicationOutcome instance
    """
    import uuid
    
    now = datetime.utcnow()
    outcome_id = f"outcome_{now.strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}"
    
    matching_data = None
    if matching_score is not None:
        matching_data = MatchingDataSnapshot(
            score_at_apply=matching_score,
            label_at_apply=matching_label or "unknown",
            decision=matching_decision
        )
    
    return ApplicationOutcome(
        outcome_id=outcome_id,
        application_id=application_id,
        job_url=job_url,
        company_name=company_name,
        job_title=job_title,
        status=OutcomeStatus.APPLIED,
        status_history=[
            StatusHistoryEntry(
                status=OutcomeStatus.APPLIED,
                timestamp=now,
                source=StatusSource.API
            )
        ],
        matching_data=matching_data,
        timeline=TimelineData(applied_at=now),
        created_at=now,
        updated_at=now
    )
```

Also create src/aria/core/outcomes/__init__.py:

```python
from .schema import (
    OutcomeStatus,
    StatusSource,
    StatusHistoryEntry,
    MatchingDataSnapshot,
    TimelineData,
    FeedbackData,
    ApplicationOutcome,
    create_outcome,
)

__all__ = [
    "OutcomeStatus",
    "StatusSource",
    "StatusHistoryEntry",
    "MatchingDataSnapshot",
    "TimelineData",
    "FeedbackData",
    "ApplicationOutcome",
    "create_outcome",
]
```
```

---

## Step ۲: OutcomeTracker

### Description
Main class for managing and storing outcomes.

### Tasks
1. OutcomeTracker class
2. CRUD operations
3. Query methods
4. Persistence (JSON/SQLite)

### Codex Prompt

```
Create OutcomeTracker in src/aria/core/outcomes/tracker.py:

Reference: Docs/Persian/outcome-tracking.md section 4

The tracker manages CRUD operations for application outcomes.

```python
"""
Outcome Tracker for ARIA.

Manages application outcomes:
- Create new outcomes when applications are submitted
- Update status as applications progress
- Query outcomes for analysis
- Auto-transition no_reply after threshold

Storage: JSON files in data/outcomes/
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator

from aria.config import get_settings
from aria.core.outcomes.schema import (
    ApplicationOutcome,
    OutcomeStatus,
    StatusSource,
    create_outcome,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class OutcomeTracker:
    """
    Tracks and manages application outcomes.
    
    Features:
    - Persistent storage in JSON files
    - Query by status, date range, company
    - Auto-detection of no_reply after threshold
    - Thread-safe operations
    """
    
    def __init__(self, storage_path: str | None = None):
        settings = get_settings()
        self.storage_path = Path(
            storage_path or settings.outcome_tracking.storage_path
        )
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.no_reply_days = settings.outcome_tracking.no_reply_after_days
        
        # Index file for fast lookups
        self._index_path = self.storage_path / "index.json"
        self._index: dict[str, str] = {}  # outcome_id -> filename
        self._load_index()
    
    def _load_index(self) -> None:
        """Load or create index."""
        if self._index_path.exists():
            with open(self._index_path) as f:
                self._index = json.load(f)
        else:
            # Rebuild index from files
            for file in self.storage_path.glob("outcome_*.json"):
                try:
                    with open(file) as f:
                        data = json.load(f)
                        self._index[data["outcome_id"]] = file.name
                except Exception as e:
                    logger.error(f"Error reading {file}: {e}")
            self._save_index()
    
    def _save_index(self) -> None:
        """Save index to file."""
        with open(self._index_path, "w") as f:
            json.dump(self._index, f, indent=2)
    
    def _outcome_path(self, outcome_id: str) -> Path:
        """Get path for outcome file."""
        filename = self._index.get(outcome_id)
        if filename:
            return self.storage_path / filename
        return self.storage_path / f"{outcome_id}.json"
    
    # ===== CRUD Operations =====
    
    def create(
        self,
        application_id: str,
        job_url: str | None = None,
        company_name: str | None = None,
        job_title: str | None = None,
        matching_score: float | None = None,
        matching_label: str | None = None,
        matching_decision: str = "apply"
    ) -> ApplicationOutcome:
        """
        Create new outcome for an application.
        
        Args:
            application_id: Execution trace ID
            job_url: Job posting URL
            company_name: Company name
            job_title: Job title
            matching_score: Match score at apply time
            matching_label: Match label
            matching_decision: Decision (apply/skip/review)
        
        Returns:
            Created ApplicationOutcome
        """
        outcome = create_outcome(
            application_id=application_id,
            job_url=job_url,
            company_name=company_name,
            job_title=job_title,
            matching_score=matching_score,
            matching_label=matching_label,
            matching_decision=matching_decision
        )
        
        self._save(outcome)
        logger.info(
            "Outcome created",
            outcome_id=outcome.outcome_id,
            application_id=application_id
        )
        
        return outcome
    
    def get(self, outcome_id: str) -> ApplicationOutcome | None:
        """Get outcome by ID."""
        path = self._outcome_path(outcome_id)
        if not path.exists():
            return None
        
        try:
            with open(path) as f:
                data = json.load(f)
                return ApplicationOutcome.model_validate(data)
        except Exception as e:
            logger.error(f"Error loading outcome {outcome_id}: {e}")
            return None
    
    def get_by_application(self, application_id: str) -> ApplicationOutcome | None:
        """Get outcome by application ID."""
        for outcome in self.list_all():
            if outcome.application_id == application_id:
                return outcome
        return None
    
    def update(
        self,
        outcome_id: str,
        new_status: OutcomeStatus,
        source: StatusSource = StatusSource.MANUAL,
        notes: str | None = None
    ) -> ApplicationOutcome | None:
        """
        Update outcome status.
        
        Args:
            outcome_id: Outcome ID
            new_status: New status
            source: Source of update
            notes: Optional notes
        
        Returns:
            Updated outcome or None if not found
        """
        outcome = self.get(outcome_id)
        if not outcome:
            logger.warning(f"Outcome not found: {outcome_id}")
            return None
        
        old_status = outcome.status
        outcome.update_status(new_status, source, notes)
        self._save(outcome)
        
        logger.info(
            "Outcome updated",
            outcome_id=outcome_id,
            old_status=old_status.value,
            new_status=new_status.value
        )
        
        return outcome
    
    def update_feedback(
        self,
        outcome_id: str,
        rejection_reason: str | None = None,
        user_notes: str | None = None,
        would_apply_again: bool | None = None
    ) -> ApplicationOutcome | None:
        """Update feedback for outcome."""
        outcome = self.get(outcome_id)
        if not outcome:
            return None
        
        if outcome.feedback is None:
            from aria.core.outcomes.schema import FeedbackData
            outcome.feedback = FeedbackData()
        
        if rejection_reason is not None:
            outcome.feedback.rejection_reason = rejection_reason
        if user_notes is not None:
            outcome.feedback.user_notes = user_notes
        if would_apply_again is not None:
            outcome.feedback.would_apply_again = would_apply_again
        
        outcome.updated_at = datetime.utcnow()
        self._save(outcome)
        
        return outcome
    
    def delete(self, outcome_id: str) -> bool:
        """Delete outcome."""
        path = self._outcome_path(outcome_id)
        if path.exists():
            path.unlink()
            if outcome_id in self._index:
                del self._index[outcome_id]
                self._save_index()
            logger.info(f"Outcome deleted: {outcome_id}")
            return True
        return False
    
    def _save(self, outcome: ApplicationOutcome) -> None:
        """Save outcome to file."""
        path = self._outcome_path(outcome.outcome_id)
        with open(path, "w") as f:
            json.dump(outcome.model_dump(mode="json"), f, indent=2, default=str)
        
        self._index[outcome.outcome_id] = path.name
        self._save_index()
    
    # ===== Query Methods =====
    
    def list_all(self) -> Iterator[ApplicationOutcome]:
        """List all outcomes."""
        for filename in self._index.values():
            path = self.storage_path / filename
            if path.exists():
                try:
                    with open(path) as f:
                        data = json.load(f)
                        yield ApplicationOutcome.model_validate(data)
                except Exception as e:
                    logger.error(f"Error loading {filename}: {e}")
    
    def list_by_status(self, status: OutcomeStatus) -> Iterator[ApplicationOutcome]:
        """List outcomes by status."""
        for outcome in self.list_all():
            if outcome.status == status:
                yield outcome
    
    def list_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime | None = None
    ) -> Iterator[ApplicationOutcome]:
        """List outcomes within date range."""
        end_date = end_date or datetime.utcnow()
        
        for outcome in self.list_all():
            if start_date <= outcome.created_at <= end_date:
                yield outcome
    
    def list_by_company(self, company_name: str) -> Iterator[ApplicationOutcome]:
        """List outcomes for a company."""
        company_lower = company_name.lower()
        for outcome in self.list_all():
            if outcome.company_name and company_lower in outcome.company_name.lower():
                yield outcome
    
    def list_pending(self) -> Iterator[ApplicationOutcome]:
        """List non-terminal outcomes."""
        for outcome in self.list_all():
            if not outcome.is_resolved():
                yield outcome
    
    def list_successful(self) -> Iterator[ApplicationOutcome]:
        """List successful outcomes (interview+)."""
        for outcome in self.list_all():
            if outcome.is_success():
                yield outcome
    
    # ===== Maintenance =====
    
    def check_no_reply(self) -> list[ApplicationOutcome]:
        """
        Check for applications that should be marked no_reply.
        
        Returns:
            List of updated outcomes
        """
        threshold = datetime.utcnow() - timedelta(days=self.no_reply_days)
        updated = []
        
        for outcome in self.list_by_status(OutcomeStatus.APPLIED):
            if outcome.timeline and outcome.timeline.applied_at < threshold:
                self.update(
                    outcome.outcome_id,
                    OutcomeStatus.NO_REPLY,
                    StatusSource.INFERRED,
                    f"No response after {self.no_reply_days} days"
                )
                updated.append(outcome)
        
        if updated:
            logger.info(f"Marked {len(updated)} outcomes as no_reply")
        
        return updated
    
    def get_stats(self) -> dict:
        """Get summary statistics."""
        stats = {
            "total": 0,
            "by_status": {},
            "success_count": 0,
            "pending_count": 0,
        }
        
        for outcome in self.list_all():
            stats["total"] += 1
            status_key = outcome.status.value
            stats["by_status"][status_key] = stats["by_status"].get(status_key, 0) + 1
            
            if outcome.is_success():
                stats["success_count"] += 1
            if not outcome.is_resolved():
                stats["pending_count"] += 1
        
        # Calculate rates
        if stats["total"] > 0:
            stats["success_rate"] = stats["success_count"] / stats["total"]
        else:
            stats["success_rate"] = 0.0
        
        return stats


# Singleton
_tracker: OutcomeTracker | None = None


def get_outcome_tracker() -> OutcomeTracker:
    """Get outcome tracker singleton."""
    global _tracker
    if _tracker is None:
        _tracker = OutcomeTracker()
    return _tracker
```
```

---

## Step ۳: OutcomeAnalyzer

### Description
Analyzer for funnel metrics and score effectiveness.

### Tasks
1. Funnel analysis
2. Score vs outcome analysis
3. Feature importance
4. Threshold recommendations

### Codex Prompt

```
Create OutcomeAnalyzer in src/aria/core/outcomes/analyzer.py:

Reference: Docs/Persian/outcome-tracking.md section 5

Analyzes outcomes to provide insights for calibration.

```python
"""
Outcome Analyzer for ARIA.

Provides analysis and insights:
- Funnel metrics (apply → interview → offer)
- Score effectiveness analysis
- Feature importance
- Threshold recommendations
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from aria.core.outcomes.schema import ApplicationOutcome, OutcomeStatus
from aria.core.outcomes.tracker import OutcomeTracker, get_outcome_tracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class FunnelMetrics:
    """Funnel conversion metrics."""
    total_applications: int = 0
    with_response: int = 0
    with_interview: int = 0
    with_offer: int = 0
    with_acceptance: int = 0
    
    # Calculated rates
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
    """Statistics for a score range."""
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
    """Recommendation for threshold adjustment."""
    current_threshold: int
    recommended_threshold: int
    rationale: str
    confidence: float  # 0-1


class OutcomeAnalyzer:
    """
    Analyzes application outcomes for insights.
    
    Provides:
    - Funnel analysis
    - Score effectiveness
    - Calibration recommendations
    """
    
    def __init__(self, tracker: OutcomeTracker | None = None):
        self.tracker = tracker or get_outcome_tracker()
    
    def analyze_funnel(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None
    ) -> FunnelMetrics:
        """
        Analyze conversion funnel.
        
        Args:
            start_date: Start of analysis period
            end_date: End of analysis period
        
        Returns:
            FunnelMetrics with conversion rates
        """
        metrics = FunnelMetrics()
        
        # Get outcomes in range
        if start_date:
            outcomes = list(self.tracker.list_by_date_range(start_date, end_date))
        else:
            outcomes = list(self.tracker.list_all())
        
        for outcome in outcomes:
            metrics.total_applications += 1
            
            # Check if got response (not applied or no_reply)
            if outcome.status not in {OutcomeStatus.APPLIED, OutcomeStatus.NO_REPLY}:
                metrics.with_response += 1
            
            # Check if got interview
            if outcome.status.value.startswith("interview") or outcome.status in {
                OutcomeStatus.OFFER,
                OutcomeStatus.OFFER_ACCEPTED,
                OutcomeStatus.OFFER_DECLINED,
            }:
                metrics.with_interview += 1
            
            # Check if got offer
            if outcome.status in {
                OutcomeStatus.OFFER,
                OutcomeStatus.OFFER_ACCEPTED,
                OutcomeStatus.OFFER_DECLINED,
            }:
                metrics.with_offer += 1
            
            # Check if accepted
            if outcome.status == OutcomeStatus.OFFER_ACCEPTED:
                metrics.with_acceptance += 1
        
        return metrics
    
    def analyze_score_effectiveness(
        self,
        buckets: list[tuple[int, int]] | None = None
    ) -> list[ScoreBucket]:
        """
        Analyze relationship between match score and outcomes.
        
        Args:
            buckets: List of (min, max) score ranges.
                     Default: [(90,100), (80,89), (75,79), (60,74)]
        
        Returns:
            List of ScoreBucket with statistics
        """
        if buckets is None:
            buckets = [
                (90, 100),
                (80, 89),
                (75, 79),
                (60, 74),
            ]
        
        # Initialize buckets
        score_buckets = []
        for min_score, max_score in buckets:
            score_buckets.append(ScoreBucket(
                range_label=f"{min_score}-{max_score}",
                min_score=min_score,
                max_score=max_score
            ))
        
        # Process outcomes
        for outcome in self.tracker.list_all():
            if not outcome.matching_data:
                continue
            
            score = outcome.matching_data.score_at_apply
            
            # Find matching bucket
            for bucket in score_buckets:
                if bucket.min_score <= score <= bucket.max_score:
                    bucket.applied += 1
                    
                    if outcome.status.value.startswith("interview") or outcome.status in {
                        OutcomeStatus.OFFER,
                        OutcomeStatus.OFFER_ACCEPTED,
                        OutcomeStatus.OFFER_DECLINED,
                    }:
                        bucket.interview += 1
                    
                    if outcome.status in {
                        OutcomeStatus.OFFER,
                        OutcomeStatus.OFFER_ACCEPTED,
                        OutcomeStatus.OFFER_DECLINED,
                    }:
                        bucket.offer += 1
                    
                    break
        
        return score_buckets
    
    def recommend_threshold(
        self,
        target_interview_rate: float = 0.30,
        min_samples: int = 10
    ) -> CalibrationRecommendation | None:
        """
        Recommend threshold adjustment based on data.
        
        Args:
            target_interview_rate: Minimum acceptable interview rate
            min_samples: Minimum samples needed for recommendation
        
        Returns:
            CalibrationRecommendation or None if insufficient data
        """
        from aria.config import get_settings
        settings = get_settings()
        
        current_threshold = settings.matching.min_score_to_apply
        
        # Analyze score effectiveness
        buckets = self.analyze_score_effectiveness()
        
        # Check if we have enough data
        total_samples = sum(b.applied for b in buckets)
        if total_samples < min_samples:
            logger.info(f"Insufficient data for recommendation: {total_samples} < {min_samples}")
            return None
        
        # Find lowest score bucket that meets target rate
        recommended = current_threshold
        
        for bucket in sorted(buckets, key=lambda b: b.min_score, reverse=True):
            if bucket.applied < 5:  # Skip buckets with too few samples
                continue
            
            if bucket.interview_rate >= target_interview_rate:
                recommended = bucket.min_score
        
        # Calculate confidence based on sample size
        confidence = min(1.0, total_samples / 100)
        
        # Generate rationale
        if recommended != current_threshold:
            if recommended > current_threshold:
                rationale = f"Scores below {recommended} have <{target_interview_rate*100:.0f}% interview rate"
            else:
                rationale = f"Scores as low as {recommended} still achieve >{target_interview_rate*100:.0f}% interview rate"
        else:
            rationale = "Current threshold appears optimal based on available data"
        
        return CalibrationRecommendation(
            current_threshold=current_threshold,
            recommended_threshold=recommended,
            rationale=rationale,
            confidence=confidence
        )
    
    def analyze_feature_importance(self) -> dict[str, Any]:
        """
        Analyze which features correlate with success.
        
        Returns:
            Dict with feature importance analysis
        """
        features = {
            "skills_score": {"success": [], "failure": []},
            "experience_score": {"success": [], "failure": []},
            "education_score": {"success": [], "failure": []},
            "domain_score": {"success": [], "failure": []},
        }
        
        for outcome in self.tracker.list_all():
            if not outcome.matching_data:
                continue
            
            is_success = outcome.is_success()
            category = "success" if is_success else "failure"
            
            if outcome.matching_data.skills_score is not None:
                features["skills_score"][category].append(
                    outcome.matching_data.skills_score
                )
            if outcome.matching_data.experience_score is not None:
                features["experience_score"][category].append(
                    outcome.matching_data.experience_score
                )
            if outcome.matching_data.education_score is not None:
                features["education_score"][category].append(
                    outcome.matching_data.education_score
                )
            if outcome.matching_data.domain_score is not None:
                features["domain_score"][category].append(
                    outcome.matching_data.domain_score
                )
        
        # Calculate averages and differences
        analysis = {}
        for feature, data in features.items():
            if data["success"] and data["failure"]:
                success_avg = sum(data["success"]) / len(data["success"])
                failure_avg = sum(data["failure"]) / len(data["failure"])
                diff = success_avg - failure_avg
                
                analysis[feature] = {
                    "success_avg": round(success_avg, 2),
                    "failure_avg": round(failure_avg, 2),
                    "difference": round(diff, 2),
                    "sample_size": len(data["success"]) + len(data["failure"])
                }
        
        # Rank by difference
        if analysis:
            ranked = sorted(
                analysis.items(),
                key=lambda x: abs(x[1]["difference"]),
                reverse=True
            )
            most_predictive = ranked[0][0] if ranked else None
            least_predictive = ranked[-1][0] if ranked else None
        else:
            most_predictive = None
            least_predictive = None
        
        return {
            "features": analysis,
            "most_predictive": most_predictive,
            "least_predictive": least_predictive,
            "recommendation": f"Consider weighting {most_predictive} higher in scoring" if most_predictive else None
        }
    
    def compare_periods(
        self,
        period1_start: datetime,
        period1_end: datetime,
        period2_start: datetime,
        period2_end: datetime
    ) -> dict[str, Any]:
        """
        Compare funnel metrics between two periods.
        
        Returns:
            Dict with comparison metrics
        """
        funnel1 = self.analyze_funnel(period1_start, period1_end)
        funnel2 = self.analyze_funnel(period2_start, period2_end)
        
        def calc_change(old: float, new: float) -> float:
            if old == 0:
                return 0
            return (new - old) / old * 100
        
        return {
            "period1": {
                "start": period1_start.isoformat(),
                "end": period1_end.isoformat(),
                "applications": funnel1.total_applications,
                "interview_rate": funnel1.interview_rate,
            },
            "period2": {
                "start": period2_start.isoformat(),
                "end": period2_end.isoformat(),
                "applications": funnel2.total_applications,
                "interview_rate": funnel2.interview_rate,
            },
            "changes": {
                "applications_change_pct": calc_change(
                    funnel1.total_applications,
                    funnel2.total_applications
                ),
                "interview_rate_change_pct": calc_change(
                    funnel1.interview_rate,
                    funnel2.interview_rate
                ),
            }
        }


# Convenience function
def get_analyzer() -> OutcomeAnalyzer:
    """Get outcome analyzer instance."""
    return OutcomeAnalyzer()
```
```

---

## Step ۴: Email Parser

### Description
Email parser for automatic interview/rejection detection.

### Tasks
1. EmailParser class
2. Keyword detection
3. IMAP integration
4. Auto-update outcomes

### Codex Prompt

```
Create Email Parser in src/aria/core/outcomes/email_parser.py:

Reference: Docs/Persian/outcome-tracking.md section 4.3

Parses emails to automatically detect interview invitations and rejections.

```python
"""
Email Parser for ARIA Outcome Tracking.

Parses incoming emails to detect:
- Interview invitations
- Rejection notifications
- Offer letters

Uses IMAP to connect to email inbox.
"""

import email
import re
from dataclasses import dataclass
from datetime import datetime
from email.header import decode_header
from typing import Iterator

from aria.config import get_settings
from aria.core.outcomes.schema import OutcomeStatus, StatusSource
from aria.core.outcomes.tracker import get_outcome_tracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ParsedEmail:
    """Parsed email with detected outcome."""
    subject: str
    sender: str
    body: str
    received_at: datetime
    detected_status: OutcomeStatus | None
    confidence: float
    matched_keywords: list[str]


class EmailParser:
    """
    Parses emails for outcome signals.
    
    Detects:
    - Interview invitations (phone, technical, onsite)
    - Rejection notifications
    - Offer notifications
    """
    
    def __init__(self):
        settings = get_settings()
        self.config = settings.outcome_tracking.email
        
        # Keyword lists
        self.interview_keywords = self.config.interview_keywords
        self.rejection_keywords = self.config.rejection_keywords
        
        # Additional patterns
        self.offer_keywords = [
            "offer letter",
            "job offer",
            "pleased to offer",
            "extend an offer",
            "compensation package"
        ]
        
        self.phone_interview_keywords = [
            "phone screen",
            "phone call",
            "phone interview",
            "brief call",
            "initial call"
        ]
        
        self.technical_interview_keywords = [
            "technical interview",
            "coding interview",
            "technical assessment",
            "take-home",
            "coding challenge"
        ]
        
        self.onsite_keywords = [
            "on-site",
            "onsite",
            "final interview",
            "meet the team",
            "office visit"
        ]
    
    def parse_email(self, subject: str, body: str, sender: str) -> ParsedEmail:
        """
        Parse a single email for outcome signals.
        
        Args:
            subject: Email subject
            body: Email body text
            sender: Sender email address
        
        Returns:
            ParsedEmail with detected status
        """
        text = f"{subject} {body}".lower()
        matched_keywords = []
        detected_status = None
        confidence = 0.0
        
        # Check for offer first (highest priority)
        for kw in self.offer_keywords:
            if kw in text:
                matched_keywords.append(kw)
                detected_status = OutcomeStatus.OFFER
                confidence = 0.9
        
        # Check for interview types
        if not detected_status:
            # Check specific interview types
            for kw in self.onsite_keywords:
                if kw in text:
                    matched_keywords.append(kw)
                    detected_status = OutcomeStatus.INTERVIEW_ONSITE
                    confidence = 0.85
                    break
            
            if not detected_status:
                for kw in self.technical_interview_keywords:
                    if kw in text:
                        matched_keywords.append(kw)
                        detected_status = OutcomeStatus.INTERVIEW_TECHNICAL
                        confidence = 0.85
                        break
            
            if not detected_status:
                for kw in self.phone_interview_keywords:
                    if kw in text:
                        matched_keywords.append(kw)
                        detected_status = OutcomeStatus.INTERVIEW_PHONE
                        confidence = 0.8
                        break
            
            # Generic interview detection
            if not detected_status:
                for kw in self.interview_keywords:
                    if kw in text:
                        matched_keywords.append(kw)
                        detected_status = OutcomeStatus.INTERVIEW_PHONE  # Default to phone
                        confidence = 0.7
                        break
        
        # Check for rejection
        if not detected_status:
            for kw in self.rejection_keywords:
                if kw in text:
                    matched_keywords.append(kw)
                    detected_status = OutcomeStatus.REJECTED_HUMAN
                    confidence = 0.8
                    break
        
        return ParsedEmail(
            subject=subject,
            sender=sender,
            body=body[:500],  # Truncate for storage
            received_at=datetime.utcnow(),
            detected_status=detected_status,
            confidence=confidence,
            matched_keywords=matched_keywords
        )
    
    def extract_company_from_email(self, sender: str, body: str) -> str | None:
        """
        Try to extract company name from email.
        
        Args:
            sender: Sender email
            body: Email body
        
        Returns:
            Company name or None
        """
        # Try to extract from sender domain
        match = re.search(r"@([a-zA-Z0-9.-]+)\.", sender)
        if match:
            domain = match.group(1)
            # Skip common email providers
            if domain.lower() not in {"gmail", "yahoo", "outlook", "hotmail", "icloud"}:
                return domain.replace("-", " ").title()
        
        # Try to find company name in body
        patterns = [
            r"at\s+([A-Z][A-Za-z0-9\s]+(?:Inc|LLC|Ltd|Corp)?)",
            r"from\s+([A-Z][A-Za-z0-9\s]+(?:Inc|LLC|Ltd|Corp)?)",
            r"([A-Z][A-Za-z0-9\s]+)\s+(?:is|would like|wants)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, body)
            if match:
                return match.group(1).strip()
        
        return None


class IMAPEmailClient:
    """
    IMAP client for fetching emails.
    
    Connects to email server and fetches unread emails.
    """
    
    def __init__(self):
        settings = get_settings()
        self.server = settings.outcome_tracking.email.imap_server
        self.port = settings.outcome_tracking.email.imap_port
        self.email = settings.outcome_tracking.email.address
        self.password = settings.outcome_tracking.email.password
        self.folder = settings.outcome_tracking.email.check_folder
        
        self._client = None
    
    def connect(self) -> bool:
        """Connect to IMAP server."""
        try:
            import imapclient
            
            self._client = imapclient.IMAPClient(self.server, port=self.port, ssl=True)
            self._client.login(self.email, self.password)
            self._client.select_folder(self.folder)
            
            logger.info("Connected to IMAP server", server=self.server)
            return True
            
        except Exception as e:
            logger.error(f"IMAP connection failed: {e}")
            return False
    
    def disconnect(self) -> None:
        """Disconnect from IMAP server."""
        if self._client:
            try:
                self._client.logout()
            except Exception:
                pass
            self._client = None
    
    def fetch_unread(self) -> Iterator[tuple[str, str, str, datetime]]:
        """
        Fetch unread emails.
        
        Yields:
            (subject, sender, body, received_at)
        """
        if not self._client:
            return
        
        try:
            # Search for unread messages
            messages = self._client.search(["UNSEEN"])
            
            for uid in messages:
                try:
                    # Fetch message
                    raw = self._client.fetch([uid], ["RFC822", "INTERNALDATE"])
                    msg_data = raw[uid]
                    
                    msg = email.message_from_bytes(msg_data[b"RFC822"])
                    received_at = msg_data[b"INTERNALDATE"]
                    
                    # Extract subject
                    subject = ""
                    if msg["subject"]:
                        decoded = decode_header(msg["subject"])
                        subject = "".join(
                            part.decode(charset or "utf-8") if isinstance(part, bytes) else part
                            for part, charset in decoded
                        )
                    
                    # Extract sender
                    sender = msg.get("from", "")
                    
                    # Extract body
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                                break
                    else:
                        body = msg.get_payload(decode=True).decode("utf-8", errors="ignore")
                    
                    yield subject, sender, body, received_at
                    
                except Exception as e:
                    logger.error(f"Error processing email {uid}: {e}")
                    
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")


async def check_emails_for_outcomes() -> int:
    """
    Check emails and update outcomes.
    
    Returns:
        Number of outcomes updated
    """
    settings = get_settings()
    
    if not settings.outcome_tracking.email.enabled:
        logger.debug("Email checking disabled")
        return 0
    
    parser = EmailParser()
    client = IMAPEmailClient()
    tracker = get_outcome_tracker()
    
    updated = 0
    
    if not client.connect():
        return 0
    
    try:
        for subject, sender, body, received_at in client.fetch_unread():
            parsed = parser.parse_email(subject, body, sender)
            
            if parsed.detected_status and parsed.confidence >= 0.7:
                # Try to find matching outcome
                company = parser.extract_company_from_email(sender, body)
                
                if company:
                    # Look for pending outcomes for this company
                    for outcome in tracker.list_pending():
                        if outcome.company_name and company.lower() in outcome.company_name.lower():
                            tracker.update(
                                outcome.outcome_id,
                                parsed.detected_status,
                                StatusSource.EMAIL_PARSE,
                                f"Detected from email: {parsed.matched_keywords}"
                            )
                            updated += 1
                            logger.info(
                                "Outcome updated from email",
                                outcome_id=outcome.outcome_id,
                                status=parsed.detected_status.value,
                                company=company
                            )
                            break
    finally:
        client.disconnect()
    
    return updated
```
```

---

## Step ۵: Reports Generator

### Description
Generate Weekly and Monthly reports.

### Tasks
1. Weekly report
2. Monthly report
3. Score analysis report
4. Output formats (text, JSON, HTML)

### Codex Prompt

```
Create Reports Generator in src/aria/core/outcomes/reports.py:

Reference: Docs/Persian/outcome-tracking.md section 7

Generates weekly and monthly outcome reports.

```python
"""
Report Generator for ARIA Outcome Tracking.

Generates:
- Weekly summary reports
- Monthly trend reports
- Score effectiveness reports
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.outcomes.analyzer import OutcomeAnalyzer, get_analyzer
from aria.core.outcomes.tracker import get_outcome_tracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """
    Generates outcome reports.
    
    Formats:
    - Text (console/file)
    - JSON (API/storage)
    - HTML (email/web)
    """
    
    def __init__(self, analyzer: OutcomeAnalyzer | None = None):
        self.analyzer = analyzer or get_analyzer()
        settings = get_settings()
        self.output_path = Path(settings.outcome_tracking.reports.output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
    
    def generate_weekly_report(
        self,
        end_date: datetime | None = None,
        format: str = "text"
    ) -> str | dict[str, Any]:
        """
        Generate weekly summary report.
        
        Args:
            end_date: End of week (default: now)
            format: Output format (text, json, html)
        
        Returns:
            Report in requested format
        """
        end_date = end_date or datetime.utcnow()
        start_date = end_date - timedelta(days=7)
        
        # Current week metrics
        funnel = self.analyzer.analyze_funnel(start_date, end_date)
        
        # Previous week for comparison
        prev_start = start_date - timedelta(days=7)
        prev_funnel = self.analyzer.analyze_funnel(prev_start, start_date)
        
        # Score effectiveness
        score_analysis = self.analyzer.analyze_score_effectiveness()
        
        # Recommendation
        recommendation = self.analyzer.recommend_threshold()
        
        data = {
            "report_type": "weekly",
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "funnel": {
                "applications": funnel.total_applications,
                "responses": funnel.with_response,
                "response_rate": round(funnel.response_rate * 100, 1),
                "interviews": funnel.with_interview,
                "interview_rate": round(funnel.interview_rate * 100, 1),
                "offers": funnel.with_offer,
                "offer_rate": round(funnel.offer_rate * 100, 1),
            },
            "comparison": {
                "prev_applications": prev_funnel.total_applications,
                "applications_change": funnel.total_applications - prev_funnel.total_applications,
                "interview_rate_change": round(
                    (funnel.interview_rate - prev_funnel.interview_rate) * 100, 1
                ),
            },
            "score_analysis": [
                {
                    "range": bucket.range_label,
                    "applied": bucket.applied,
                    "interview_rate": round(bucket.interview_rate * 100, 1),
                }
                for bucket in score_analysis
            ],
            "recommendation": {
                "current_threshold": recommendation.current_threshold if recommendation else None,
                "recommended_threshold": recommendation.recommended_threshold if recommendation else None,
                "rationale": recommendation.rationale if recommendation else None,
            },
            "generated_at": datetime.utcnow().isoformat(),
        }
        
        if format == "json":
            return data
        elif format == "html":
            return self._render_html_report(data, "weekly")
        else:
            return self._render_text_report(data, "weekly")
    
    def generate_monthly_report(
        self,
        end_date: datetime | None = None,
        format: str = "text"
    ) -> str | dict[str, Any]:
        """
        Generate monthly trend report.
        
        Args:
            end_date: End of month (default: now)
            format: Output format (text, json, html)
        
        Returns:
            Report in requested format
        """
        end_date = end_date or datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        
        # Monthly metrics
        funnel = self.analyzer.analyze_funnel(start_date, end_date)
        
        # Weekly breakdown
        weeks = []
        current = start_date
        while current < end_date:
            week_end = min(current + timedelta(days=7), end_date)
            week_funnel = self.analyzer.analyze_funnel(current, week_end)
            weeks.append({
                "week_start": current.strftime("%Y-%m-%d"),
                "applications": week_funnel.total_applications,
                "interview_rate": round(week_funnel.interview_rate * 100, 1),
            })
            current = week_end
        
        # Feature analysis
        feature_analysis = self.analyzer.analyze_feature_importance()
        
        data = {
            "report_type": "monthly",
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "summary": {
                "total_applications": funnel.total_applications,
                "total_interviews": funnel.with_interview,
                "total_offers": funnel.with_offer,
                "overall_interview_rate": round(funnel.interview_rate * 100, 1),
                "overall_offer_rate": round(funnel.offer_rate * 100, 1),
            },
            "weekly_trend": weeks,
            "feature_analysis": {
                "most_predictive": feature_analysis.get("most_predictive"),
                "recommendation": feature_analysis.get("recommendation"),
            },
            "generated_at": datetime.utcnow().isoformat(),
        }
        
        if format == "json":
            return data
        elif format == "html":
            return self._render_html_report(data, "monthly")
        else:
            return self._render_text_report(data, "monthly")
    
    def _render_text_report(self, data: dict, report_type: str) -> str:
        """Render report as text."""
        if report_type == "weekly":
            return self._render_weekly_text(data)
        else:
            return self._render_monthly_text(data)
    
    def _render_weekly_text(self, data: dict) -> str:
        """Render weekly report as text."""
        lines = [
            "╔══════════════════════════════════════════════════════════════════╗",
            "║            WorkFinder Weekly Outcome Report                      ║",
            f"║              {data['period']['start'][:10]} to {data['period']['end'][:10]}             ║",
            "╠══════════════════════════════════════════════════════════════════╣",
            "║                                                                  ║",
            "║  📊 Funnel This Week                                            ║",
            "║  ───────────────────────────────────────────────────────────────║",
            f"║  Applications:     {data['funnel']['applications']:<10}                              ║",
            f"║  Responses:        {data['funnel']['responses']:<5} ({data['funnel']['response_rate']}%)                         ║",
            f"║  Interviews:       {data['funnel']['interviews']:<5} ({data['funnel']['interview_rate']}%)                         ║",
            f"║  Offers:           {data['funnel']['offers']:<5} ({data['funnel']['offer_rate']}%)                          ║",
            "║                                                                  ║",
            "║  📈 Comparison to Last Week                                     ║",
            "║  ───────────────────────────────────────────────────────────────║",
        ]
        
        app_change = data['comparison']['applications_change']
        app_pct = (app_change / data['comparison']['prev_applications'] * 100) if data['comparison']['prev_applications'] > 0 else 0
        arrow = "↑" if app_change > 0 else "↓" if app_change < 0 else "→"
        lines.append(f"║  Applications:     {app_change:+d} ({arrow}{abs(app_pct):.0f}%)                               ║")
        
        int_change = data['comparison']['interview_rate_change']
        arrow = "↑" if int_change > 0 else "↓" if int_change < 0 else "→"
        lines.append(f"║  Interview Rate:   {int_change:+.0f}% ({arrow})                                 ║")
        
        lines.extend([
            "║                                                                  ║",
            "║  🎯 Score Effectiveness                                         ║",
            "║  ───────────────────────────────────────────────────────────────║",
        ])
        
        for bucket in data['score_analysis']:
            if bucket['applied'] > 0:
                status = "✅" if bucket['interview_rate'] >= 30 else "⚠️" if bucket['interview_rate'] >= 20 else "❌"
                lines.append(f"║  Score {bucket['range']}: {bucket['interview_rate']:.0f}% interview rate {status}             ║")
        
        if data['recommendation']['recommended_threshold']:
            lines.extend([
                "║                                                                  ║",
                "║  💡 Recommendation                                              ║",
                "║  ───────────────────────────────────────────────────────────────║",
            ])
            if data['recommendation']['current_threshold'] != data['recommendation']['recommended_threshold']:
                lines.append(f"║  Consider changing threshold to {data['recommendation']['recommended_threshold']}                      ║")
            else:
                lines.append("║  Current threshold appears optimal                            ║")
        
        lines.extend([
            "║                                                                  ║",
            "╚══════════════════════════════════════════════════════════════════╝",
        ])
        
        return "\n".join(lines)
    
    def _render_monthly_text(self, data: dict) -> str:
        """Render monthly report as text."""
        lines = [
            "╔══════════════════════════════════════════════════════════════════╗",
            "║            WorkFinder Monthly Outcome Report                     ║",
            f"║              {data['period']['start'][:10]} to {data['period']['end'][:10]}             ║",
            "╠══════════════════════════════════════════════════════════════════╣",
            "║                                                                  ║",
            "║  📊 Monthly Summary                                             ║",
            "║  ───────────────────────────────────────────────────────────────║",
            f"║  Total Applications: {data['summary']['total_applications']:<10}                          ║",
            f"║  Total Interviews:   {data['summary']['total_interviews']:<10}                          ║",
            f"║  Total Offers:       {data['summary']['total_offers']:<10}                          ║",
            f"║  Interview Rate:     {data['summary']['overall_interview_rate']}%                               ║",
            "║                                                                  ║",
            "║  📈 Weekly Trend                                                ║",
            "║  ───────────────────────────────────────────────────────────────║",
        ]
        
        for week in data['weekly_trend']:
            bar_len = int(week['interview_rate'] / 5)  # 5% per char
            bar = "█" * bar_len
            lines.append(f"║  {week['week_start']}: {bar:<20} {week['interview_rate']}%    ║")
        
        lines.extend([
            "║                                                                  ║",
            "╚══════════════════════════════════════════════════════════════════╝",
        ])
        
        return "\n".join(lines)
    
    def _render_html_report(self, data: dict, report_type: str) -> str:
        """Render report as HTML."""
        # Simple HTML template
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>WorkFinder {report_type.title()} Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
        .metric {{ font-size: 24px; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>WorkFinder {report_type.title()} Outcome Report</h1>
    <p>Period: {data['period']['start'][:10]} to {data['period']['end'][:10]}</p>
    
    <h2>Funnel Metrics</h2>
    <table>
        <tr>
            <th>Metric</th>
            <th>Count</th>
            <th>Rate</th>
        </tr>
"""
        
        if report_type == "weekly":
            html += f"""
        <tr>
            <td>Applications</td>
            <td class="metric">{data['funnel']['applications']}</td>
            <td>-</td>
        </tr>
        <tr>
            <td>Responses</td>
            <td>{data['funnel']['responses']}</td>
            <td>{data['funnel']['response_rate']}%</td>
        </tr>
        <tr>
            <td>Interviews</td>
            <td>{data['funnel']['interviews']}</td>
            <td>{data['funnel']['interview_rate']}%</td>
        </tr>
        <tr>
            <td>Offers</td>
            <td>{data['funnel']['offers']}</td>
            <td>{data['funnel']['offer_rate']}%</td>
        </tr>
"""
        
        html += """
    </table>
    
    <p><small>Generated: """ + data['generated_at'][:19] + """</small></p>
</body>
</html>
"""
        return html
    
    def save_report(
        self,
        report: str | dict,
        filename: str,
        format: str = "text"
    ) -> Path:
        """Save report to file."""
        if format == "json":
            import json
            filepath = self.output_path / f"{filename}.json"
            with open(filepath, "w") as f:
                json.dump(report, f, indent=2)
        elif format == "html":
            filepath = self.output_path / f"{filename}.html"
            with open(filepath, "w") as f:
                f.write(report)
        else:
            filepath = self.output_path / f"{filename}.txt"
            with open(filepath, "w") as f:
                f.write(report)
        
        logger.info(f"Report saved: {filepath}")
        return filepath


def generate_and_save_weekly() -> Path:
    """Generate and save weekly report."""
    generator = ReportGenerator()
    report = generator.generate_weekly_report(format="text")
    
    filename = f"weekly_{datetime.utcnow().strftime('%Y%m%d')}"
    return generator.save_report(report, filename)


def generate_and_save_monthly() -> Path:
    """Generate and save monthly report."""
    generator = ReportGenerator()
    report = generator.generate_monthly_report(format="text")
    
    filename = f"monthly_{datetime.utcnow().strftime('%Y%m')}"
    return generator.save_report(report, filename)
```
```

---

## Step ۶: CLI و API Endpoints

### Description
CLI and API commands for outcome tracking.

### Tasks
1. CLI commands
2. API endpoints
3. Integration with main app

### Codex Prompt

```
Create CLI commands and API endpoints for Outcome Tracking:

1. Add to src/aria/api/routes/outcomes.py:

```python
"""
API routes for Outcome Tracking.

Endpoints:
- POST /api/outcomes - Create/update outcome
- GET /api/outcomes - List outcomes
- GET /api/outcomes/{id} - Get specific outcome
- PATCH /api/outcomes/{id}/status - Update status
- GET /api/outcomes/stats - Get statistics
- GET /api/outcomes/report/weekly - Get weekly report
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from aria.core.outcomes import (
    OutcomeStatus,
    StatusSource,
    get_outcome_tracker,
)
from aria.core.outcomes.analyzer import get_analyzer
from aria.core.outcomes.reports import ReportGenerator

router = APIRouter(prefix="/outcomes", tags=["outcomes"])


class CreateOutcomeRequest(BaseModel):
    application_id: str
    job_url: str | None = None
    company_name: str | None = None
    job_title: str | None = None
    matching_score: float | None = None
    matching_label: str | None = None


class UpdateStatusRequest(BaseModel):
    status: OutcomeStatus
    source: StatusSource = StatusSource.API
    notes: str | None = None


class UpdateFeedbackRequest(BaseModel):
    rejection_reason: str | None = None
    user_notes: str | None = None
    would_apply_again: bool | None = None


@router.post("")
async def create_outcome(request: CreateOutcomeRequest) -> dict[str, Any]:
    """Create new outcome."""
    tracker = get_outcome_tracker()
    
    outcome = tracker.create(
        application_id=request.application_id,
        job_url=request.job_url,
        company_name=request.company_name,
        job_title=request.job_title,
        matching_score=request.matching_score,
        matching_label=request.matching_label
    )
    
    return {"outcome_id": outcome.outcome_id, "status": outcome.status.value}


@router.get("")
async def list_outcomes(
    status: OutcomeStatus | None = None,
    company: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0
) -> dict[str, Any]:
    """List outcomes with filters."""
    tracker = get_outcome_tracker()
    
    if status:
        outcomes = list(tracker.list_by_status(status))
    elif company:
        outcomes = list(tracker.list_by_company(company))
    else:
        outcomes = list(tracker.list_all())
    
    # Apply pagination
    total = len(outcomes)
    outcomes = outcomes[offset:offset + limit]
    
    return {
        "total": total,
        "outcomes": [o.model_dump(mode="json") for o in outcomes]
    }


@router.get("/stats")
async def get_stats() -> dict[str, Any]:
    """Get outcome statistics."""
    tracker = get_outcome_tracker()
    return tracker.get_stats()


@router.get("/report/weekly")
async def get_weekly_report(format: str = "json") -> dict[str, Any] | str:
    """Get weekly report."""
    generator = ReportGenerator()
    return generator.generate_weekly_report(format=format)


@router.get("/report/monthly")
async def get_monthly_report(format: str = "json") -> dict[str, Any] | str:
    """Get monthly report."""
    generator = ReportGenerator()
    return generator.generate_monthly_report(format=format)


@router.get("/{outcome_id}")
async def get_outcome(outcome_id: str) -> dict[str, Any]:
    """Get specific outcome."""
    tracker = get_outcome_tracker()
    outcome = tracker.get(outcome_id)
    
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    
    return outcome.model_dump(mode="json")


@router.patch("/{outcome_id}/status")
async def update_status(
    outcome_id: str,
    request: UpdateStatusRequest
) -> dict[str, Any]:
    """Update outcome status."""
    tracker = get_outcome_tracker()
    
    outcome = tracker.update(
        outcome_id,
        request.status,
        request.source,
        request.notes
    )
    
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    
    return {"outcome_id": outcome.outcome_id, "status": outcome.status.value}


@router.patch("/{outcome_id}/feedback")
async def update_feedback(
    outcome_id: str,
    request: UpdateFeedbackRequest
) -> dict[str, Any]:
    """Update outcome feedback."""
    tracker = get_outcome_tracker()
    
    outcome = tracker.update_feedback(
        outcome_id,
        request.rejection_reason,
        request.user_notes,
        request.would_apply_again
    )
    
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    
    return {"outcome_id": outcome.outcome_id, "feedback_updated": True}


@router.delete("/{outcome_id}")
async def delete_outcome(outcome_id: str) -> dict[str, Any]:
    """Delete outcome."""
    tracker = get_outcome_tracker()
    
    if not tracker.delete(outcome_id):
        raise HTTPException(status_code=404, detail="Outcome not found")
    
    return {"deleted": True}
```

2. Add CLI commands to src/aria/cli/commands/outcome.py:

```python
"""
CLI commands for Outcome Tracking.

Commands:
- aria outcome list
- aria outcome update <id> <status>
- aria outcome report weekly
- aria outcome check-no-reply
"""

import click

from aria.core.outcomes import OutcomeStatus, StatusSource, get_outcome_tracker
from aria.core.outcomes.reports import generate_and_save_weekly, generate_and_save_monthly, ReportGenerator


@click.group()
def outcome():
    """Outcome tracking commands."""
    pass


@outcome.command()
@click.option("--status", type=click.Choice([s.value for s in OutcomeStatus]), help="Filter by status")
@click.option("--company", help="Filter by company")
@click.option("--limit", default=20, help="Max results")
def list(status: str | None, company: str | None, limit: int):
    """List application outcomes."""
    tracker = get_outcome_tracker()
    
    if status:
        outcomes = list(tracker.list_by_status(OutcomeStatus(status)))[:limit]
    elif company:
        outcomes = list(tracker.list_by_company(company))[:limit]
    else:
        outcomes = list(tracker.list_all())[:limit]
    
    if not outcomes:
        click.echo("No outcomes found.")
        return
    
    click.echo(f"\nFound {len(outcomes)} outcomes:\n")
    for o in outcomes:
        icon = "✓" if o.is_success() else "○" if not o.is_resolved() else "✗"
        click.echo(f"  {icon} {o.outcome_id}")
        click.echo(f"    Company: {o.company_name or 'Unknown'}")
        click.echo(f"    Status: {o.status.value}")
        if o.matching_data:
            click.echo(f"    Score: {o.matching_data.score_at_apply}")
        click.echo()


@outcome.command()
@click.argument("outcome_id")
@click.argument("status", type=click.Choice([s.value for s in OutcomeStatus]))
@click.option("--notes", help="Optional notes")
def update(outcome_id: str, status: str, notes: str | None):
    """Update outcome status."""
    tracker = get_outcome_tracker()
    
    outcome = tracker.update(
        outcome_id,
        OutcomeStatus(status),
        StatusSource.MANUAL,
        notes
    )
    
    if outcome:
        click.echo(f"✓ Updated {outcome_id} to {status}")
    else:
        click.echo(f"✗ Outcome not found: {outcome_id}")


@outcome.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text")
@click.option("--save", is_flag=True, help="Save to file")
def weekly(format: str, save: bool):
    """Generate weekly report."""
    generator = ReportGenerator()
    report = generator.generate_weekly_report(format=format)
    
    if format == "json":
        import json
        click.echo(json.dumps(report, indent=2))
    else:
        click.echo(report)
    
    if save:
        path = generate_and_save_weekly()
        click.echo(f"\nSaved to: {path}")


@outcome.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text")
@click.option("--save", is_flag=True, help="Save to file")
def monthly(format: str, save: bool):
    """Generate monthly report."""
    generator = ReportGenerator()
    report = generator.generate_monthly_report(format=format)
    
    if format == "json":
        import json
        click.echo(json.dumps(report, indent=2))
    else:
        click.echo(report)
    
    if save:
        path = generate_and_save_monthly()
        click.echo(f"\nSaved to: {path}")


@outcome.command("check-no-reply")
def check_no_reply():
    """Check and mark no-reply outcomes."""
    tracker = get_outcome_tracker()
    updated = tracker.check_no_reply()
    
    if updated:
        click.echo(f"✓ Marked {len(updated)} outcomes as no_reply:")
        for o in updated:
            click.echo(f"  - {o.outcome_id} ({o.company_name})")
    else:
        click.echo("No outcomes to update.")


@outcome.command()
def stats():
    """Show outcome statistics."""
    tracker = get_outcome_tracker()
    stats = tracker.get_stats()
    
    click.echo("\n📊 Outcome Statistics\n")
    click.echo(f"Total: {stats['total']}")
    click.echo(f"Success Rate: {stats['success_rate']*100:.1f}%")
    click.echo(f"Pending: {stats['pending_count']}")
    click.echo("\nBy Status:")
    for status, count in sorted(stats['by_status'].items()):
        click.echo(f"  {status}: {count}")
```

Add to main CLI:

```python
# In src/aria/cli/main.py
from aria.cli.commands.outcome import outcome

cli.add_command(outcome)
```
```

---

## ✅ Phase Completion Checklist

### کد
- [ ] `src/aria/core/outcomes/schema.py` — ApplicationOutcome Schema
- [ ] `src/aria/core/outcomes/tracker.py` — OutcomeTracker
- [ ] `src/aria/core/outcomes/analyzer.py` — OutcomeAnalyzer
- [ ] `src/aria/core/outcomes/email_parser.py` — Email Parser
- [ ] `src/aria/core/outcomes/reports.py` — Report Generator
- [ ] `src/aria/api/routes/outcomes.py` — API Endpoints
- [ ] `src/aria/cli/commands/outcome.py` — CLI Commands

### تست
- [ ] `tests/unit/outcomes/test_schema.py`
- [ ] `tests/unit/outcomes/test_tracker.py`
- [ ] `tests/unit/outcomes/test_analyzer.py`
- [ ] `tests/unit/outcomes/test_reports.py`
- [ ] `tests/integration/test_outcomes_api.py`

### Config
- [ ] `config/outcome_tracking.yaml`

### Data
- [ ] `data/outcomes/` directory created

---

## 📤 Phase outputs

After completing this phase:

1. **Full Outcome Tracking** — from apply to offer
2. **11 states** — Applied → Interview → Offer → Accepted
3. **Email Integration** — automatic detection from email
4. **Analytics** — Funnel metrics and score analysis
5. **Reports** — Weekly/Monthly reports
6. **Calibration** — suggested new threshold

---

## 🔗 Next phase

[Phase 17: User Context Management →](phase-17-user-context.md)
