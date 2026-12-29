---
title: "Phase 26: Outcome Tracking — سیستم پیگیری نتایج"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-25"]
enables: ["phase-27"]
---

# فاز ۲۶: Outcome Tracking (پیگیری نتایج)

## 🎯 هدف فاز

پیاده‌سازی سیستم کامل **پیگیری نتایج اپلای‌ها** از لحظه apply تا interview/offer/reject:
- **ApplicationOutcome Schema** با 11 وضعیت
- **OutcomeTracker** برای مدیریت outcomes
- **OutcomeAnalyzer** برای تحلیل funnel
- **Email/Calendar Integration** برای تشخیص خودکار
- **Calibration System** برای بهینه‌سازی thresholds
- **Reports** (Weekly/Monthly)

> 📊 **اهمیت:** بدون این سیستم، نمی‌توانیم matching را calibrate کنیم و بفهمیم چرا بعضی اپلای‌ها موفق می‌شوند.

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۱۵ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.plugins.job_apply import JobApplyPlugin; print('JobApply OK')"
python -c "from aria.adapters.redis import get_state_store; print('Redis OK')"
```

### ایجاد ساختار فولدرها

```bash
# ایجاد دایرکتوری outcome tracking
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

### پکیج‌های Python مورد نیاز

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
# اضافه کنید به .env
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

### فایل‌های config مورد نیاز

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

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # از فاز ۳
│   │   ├── memory/         # از فاز ۲
│   │   └── outcomes/       # ← ایجاد می‌کنیم
│   ├── plugins/
│   │   └── job_apply/      # از فاز ۶
│   └── adapters/
│       └── redis/          # از فاز ۱
├── config/
│   └── outcome_tracking.yaml  # ← ایجاد می‌کنیم
├── data/
│   └── outcomes/           # ← ایجاد می‌کنیم
└── .env
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **Outcome Tracking Spec** | 📖 Docs | Docs/Persian/outcome-tracking.md |
| **AIHawk** | 💡 Idea | Application tracking patterns |
| **imaplib/imapclient** | 📥 pip install | Email parsing |
| **Google Calendar API** | 📥 pip install | Calendar integration |

---

## گام ۱: ApplicationOutcome Schema

### توضیح
تعریف schema برای ذخیره وضعیت هر اپلای با 11 حالت ممکن.

### کارها
1. OutcomeStatus enum
2. ApplicationOutcome Pydantic model
3. StatusHistory model
4. MatchingData model

### پرامپت Codex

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

## گام ۲: OutcomeTracker

### توضیح
کلاس اصلی برای مدیریت و ذخیره outcomes.

### کارها
1. OutcomeTracker class
2. CRUD operations
3. Query methods
4. Persistence (JSON/SQLite)

### پرامپت Codex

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

## گام ۳: OutcomeAnalyzer

### توضیح
تحلیل‌گر برای funnel metrics و score effectiveness.

### کارها
1. Funnel analysis
2. Score vs outcome analysis
3. Feature importance
4. Threshold recommendations

### پرامپت Codex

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

## گام ۴: Email Parser

### توضیح
پارسر ایمیل برای تشخیص خودکار interview/rejection.

### کارها
1. EmailParser class
2. Keyword detection
3. IMAP integration
4. Auto-update outcomes

### پرامپت Codex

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

## گام ۵: Reports Generator

### توضیح
تولید گزارش‌های Weekly و Monthly.

### کارها
1. Weekly report
2. Monthly report
3. Score analysis report
4. Output formats (text, JSON, HTML)

### پرامپت Codex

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

## گام ۶: CLI و API Endpoints

### توضیح
دستورات CLI و API برای outcome tracking.

### کارها
1. CLI commands
2. API endpoints
3. Integration with main app

### پرامپت Codex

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

## 🆕 بخش جدید: Business Intelligence & ROI Tracking

### 🎯 هدف این بخش

ترک کردن تحلیل‌ها فراتر از outcome tracking ساده و ارائه insights قابل اقدام برای بهبود استراتژی job search کاربر:
- **Funnel Analytics** — از کجا تا کجا؟
- **ROI Calculation** — زمان صرف شده vs نتیجه
- **Trend Analysis** — تغییرات در طول زمان
- **Actionable Insights** — توصیه‌های مبتنی بر داده

### Business Intelligence Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│              BI & ROI Tracking Architecture                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌───────────────┐     ┌───────────────┐     ┌───────────────┐          │
│  │ Data Sources  │     │ Processing    │     │ Insights      │          │
│  ├───────────────┤     ├───────────────┤     ├───────────────┤          │
│  │ • Outcomes    │ ──► │ • Aggregation │ ──► │ • Dashboards  │          │
│  │ • Time Logs   │     │ • Funnels     │     │ • Reports     │          │
│  │ • Job Data    │     │ • ROI Calc    │     │ • Alerts      │          │
│  │ • User Actions│     │ • Trends      │     │ • Recommendations        │
│  └───────────────┘     └───────────────┘     └───────────────┘          │
│                                                                           │
│  Key Metrics:                                                            │
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │ • Application Rate (apps/hour)                                       ││
│  │ • Interview Conversion Rate (interviews/applications)               ││
│  │ • Offer Rate (offers/interviews)                                    ││
│  │ • Time to Outcome (days from apply to resolution)                   ││
│  │ • Time Investment (hours spent per successful outcome)              ││
│  │ • Score Effectiveness (correlation: match score → outcome)          ││
│  │ • Platform ROI (success rate by job platform)                       ││
│  └─────────────────────────────────────────────────────────────────────┘│
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### گام ۸: BI Analytics Engine

```
Create BI Analytics in src/aria/core/outcomes/analytics.py:

```python
# src/aria/core/outcomes/analytics.py
"""
Business Intelligence and Analytics for ARIA.

Provides:
- Funnel analysis
- ROI calculations
- Trend detection
- Actionable insights
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from collections import defaultdict
from pydantic import BaseModel, Field
import statistics

from aria.core.outcomes.schema import (
    ApplicationOutcome,
    OutcomeStatus,
)
from aria.core.outcomes.tracker import OutcomeTracker, get_outcome_tracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class MetricPeriod(str, Enum):
    """Time periods for metrics."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ALL_TIME = "all_time"


class TrendDirection(str, Enum):
    """Direction of a trend."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


class FunnelStage(str, Enum):
    """Stages in the application funnel."""
    VIEWED = "viewed"  # Job was viewed
    MATCHED = "matched"  # Match score calculated
    APPLIED = "applied"  # Application submitted
    RESPONDED = "responded"  # Got any response
    INTERVIEWED = "interviewed"  # Got interview
    OFFERED = "offered"  # Received offer
    ACCEPTED = "accepted"  # Accepted offer


class FunnelMetrics(BaseModel):
    """Metrics for funnel analysis."""
    period: MetricPeriod
    start_date: datetime
    end_date: datetime
    
    # Counts at each stage
    stages: dict[FunnelStage, int] = Field(default_factory=dict)
    
    # Conversion rates
    conversions: dict[str, float] = Field(default_factory=dict)
    
    # Dropoff points
    dropoff_rates: dict[FunnelStage, float] = Field(default_factory=dict)


class ROIMetrics(BaseModel):
    """Return on Investment metrics."""
    period: MetricPeriod
    
    # Time investment
    total_time_hours: float = 0.0
    time_per_application_minutes: float = 0.0
    time_per_interview_hours: float = 0.0
    time_per_offer_hours: float = 0.0
    
    # Efficiency
    applications_per_hour: float = 0.0
    successful_outcomes: int = 0
    
    # Value (if salary data available)
    estimated_salary_gained: float | None = None
    time_saved_vs_manual_hours: float | None = None
    
    # Comparison
    comparison_to_industry: dict[str, float] = Field(default_factory=dict)


class TrendMetric(BaseModel):
    """A metric with trend information."""
    name: str
    current_value: float
    previous_value: float
    change_percent: float
    direction: TrendDirection
    period: MetricPeriod


class InsightSeverity(str, Enum):
    """Severity/importance of an insight."""
    INFO = "info"
    SUGGESTION = "suggestion"
    WARNING = "warning"
    CRITICAL = "critical"


class Insight(BaseModel):
    """An actionable insight from the data."""
    insight_id: str
    title: str
    description: str
    severity: InsightSeverity
    
    # Evidence
    metric_name: str
    metric_value: float
    benchmark_value: float | None = None
    
    # Action
    suggested_action: str
    expected_impact: str | None = None
    
    # Metadata
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    category: str = "general"


class BIAnalytics:
    """
    Business Intelligence Analytics Engine.
    
    Analyzes outcome data to provide insights and ROI metrics.
    """
    
    # Industry benchmarks
    BENCHMARKS = {
        "interview_rate": 0.10,  # 10% of applications → interview
        "offer_rate": 0.30,  # 30% of interviews → offer
        "accept_rate": 0.80,  # 80% of offers → accepted
        "avg_time_to_response_days": 14,
        "avg_applications_per_week": 10,
    }
    
    def __init__(self, tracker: OutcomeTracker | None = None):
        self._tracker = tracker or get_outcome_tracker()
    
    def calculate_funnel(
        self,
        period: MetricPeriod = MetricPeriod.MONTHLY,
        start_date: datetime | None = None,
        end_date: datetime | None = None
    ) -> FunnelMetrics:
        """
        Calculate funnel metrics for a period.
        """
        if end_date is None:
            end_date = datetime.utcnow()
        
        if start_date is None:
            start_date = self._get_period_start(end_date, period)
        
        outcomes = self._get_outcomes_in_range(start_date, end_date)
        
        # Count at each stage
        stages = {stage: 0 for stage in FunnelStage}
        
        for outcome in outcomes:
            stages[FunnelStage.APPLIED] += 1
            
            if outcome.status != OutcomeStatus.NO_REPLY:
                stages[FunnelStage.RESPONDED] += 1
            
            if outcome.status in [
                OutcomeStatus.PHONE_SCREEN,
                OutcomeStatus.INTERVIEW,
                OutcomeStatus.FINAL_INTERVIEW,
                OutcomeStatus.OFFER,
                OutcomeStatus.ACCEPTED,
                OutcomeStatus.REJECTED_AFTER_INTERVIEW,
            ]:
                stages[FunnelStage.INTERVIEWED] += 1
            
            if outcome.status in [
                OutcomeStatus.OFFER,
                OutcomeStatus.ACCEPTED,
                OutcomeStatus.DECLINED,
            ]:
                stages[FunnelStage.OFFERED] += 1
            
            if outcome.status == OutcomeStatus.ACCEPTED:
                stages[FunnelStage.ACCEPTED] += 1
        
        # Calculate conversions
        conversions = {}
        if stages[FunnelStage.APPLIED] > 0:
            conversions["response_rate"] = (
                stages[FunnelStage.RESPONDED] / stages[FunnelStage.APPLIED]
            )
            conversions["interview_rate"] = (
                stages[FunnelStage.INTERVIEWED] / stages[FunnelStage.APPLIED]
            )
        
        if stages[FunnelStage.INTERVIEWED] > 0:
            conversions["offer_rate"] = (
                stages[FunnelStage.OFFERED] / stages[FunnelStage.INTERVIEWED]
            )
        
        if stages[FunnelStage.OFFERED] > 0:
            conversions["accept_rate"] = (
                stages[FunnelStage.ACCEPTED] / stages[FunnelStage.OFFERED]
            )
        
        # Calculate dropoff
        dropoff = {}
        stage_order = list(FunnelStage)
        for i in range(len(stage_order) - 1):
            current = stage_order[i]
            next_stage = stage_order[i + 1]
            if stages[current] > 0:
                dropoff[current] = 1 - (stages[next_stage] / stages[current])
        
        return FunnelMetrics(
            period=period,
            start_date=start_date,
            end_date=end_date,
            stages=stages,
            conversions=conversions,
            dropoff_rates=dropoff,
        )
    
    def calculate_roi(
        self,
        period: MetricPeriod = MetricPeriod.MONTHLY,
        time_logs: list[dict] | None = None
    ) -> ROIMetrics:
        """
        Calculate ROI metrics.
        
        Args:
            period: Time period for calculation
            time_logs: Optional list of time tracking records
        """
        end_date = datetime.utcnow()
        start_date = self._get_period_start(end_date, period)
        
        outcomes = self._get_outcomes_in_range(start_date, end_date)
        
        # Calculate basic metrics
        total_applications = len(outcomes)
        successful = sum(
            1 for o in outcomes
            if o.status in [OutcomeStatus.OFFER, OutcomeStatus.ACCEPTED]
        )
        interviews = sum(
            1 for o in outcomes
            if o.status in [
                OutcomeStatus.PHONE_SCREEN,
                OutcomeStatus.INTERVIEW,
                OutcomeStatus.FINAL_INTERVIEW,
                OutcomeStatus.OFFER,
                OutcomeStatus.ACCEPTED,
            ]
        )
        
        # Time calculations (from time logs if available)
        total_hours = 0.0
        if time_logs:
            total_hours = sum(log.get("duration_hours", 0) for log in time_logs)
        else:
            # Estimate: 5 minutes per application average
            total_hours = (total_applications * 5) / 60
        
        metrics = ROIMetrics(
            period=period,
            total_time_hours=total_hours,
            successful_outcomes=successful,
        )
        
        if total_applications > 0:
            metrics.time_per_application_minutes = (total_hours * 60) / total_applications
            metrics.applications_per_hour = total_applications / max(total_hours, 0.1)
        
        if interviews > 0:
            metrics.time_per_interview_hours = total_hours / interviews
        
        if successful > 0:
            metrics.time_per_offer_hours = total_hours / successful
        
        # Estimate time saved vs manual
        # Assume manual application takes 20 minutes on average
        manual_time = (total_applications * 20) / 60
        metrics.time_saved_vs_manual_hours = manual_time - total_hours
        
        # Compare to benchmarks
        funnel = self.calculate_funnel(period)
        if funnel.conversions.get("interview_rate"):
            metrics.comparison_to_industry["interview_rate_vs_benchmark"] = (
                funnel.conversions["interview_rate"] / self.BENCHMARKS["interview_rate"]
            )
        
        return metrics
    
    def detect_trends(
        self,
        metrics: list[str] | None = None,
        periods_to_compare: int = 2
    ) -> list[TrendMetric]:
        """
        Detect trends in key metrics.
        """
        if metrics is None:
            metrics = [
                "applications_count",
                "interview_rate",
                "response_rate",
                "avg_time_to_response",
            ]
        
        trends = []
        
        # Calculate current and previous period
        current_funnel = self.calculate_funnel(MetricPeriod.WEEKLY)
        
        prev_end = current_funnel.start_date
        prev_start = self._get_period_start(prev_end, MetricPeriod.WEEKLY)
        previous_funnel = self.calculate_funnel(
            MetricPeriod.WEEKLY,
            start_date=prev_start,
            end_date=prev_end
        )
        
        # Compare each metric
        metric_pairs = [
            (
                "Applications",
                current_funnel.stages.get(FunnelStage.APPLIED, 0),
                previous_funnel.stages.get(FunnelStage.APPLIED, 0),
            ),
            (
                "Interview Rate",
                current_funnel.conversions.get("interview_rate", 0) * 100,
                previous_funnel.conversions.get("interview_rate", 0) * 100,
            ),
            (
                "Response Rate",
                current_funnel.conversions.get("response_rate", 0) * 100,
                previous_funnel.conversions.get("response_rate", 0) * 100,
            ),
        ]
        
        for name, current, previous in metric_pairs:
            if previous > 0:
                change = ((current - previous) / previous) * 100
            else:
                change = 100 if current > 0 else 0
            
            if change > 5:
                direction = TrendDirection.UP
            elif change < -5:
                direction = TrendDirection.DOWN
            else:
                direction = TrendDirection.STABLE
            
            trends.append(TrendMetric(
                name=name,
                current_value=current,
                previous_value=previous,
                change_percent=round(change, 1),
                direction=direction,
                period=MetricPeriod.WEEKLY,
            ))
        
        return trends
    
    def generate_insights(self) -> list[Insight]:
        """
        Generate actionable insights from the data.
        """
        insights = []
        
        funnel = self.calculate_funnel(MetricPeriod.MONTHLY)
        roi = self.calculate_roi(MetricPeriod.MONTHLY)
        trends = self.detect_trends()
        
        # Insight 1: Low response rate
        response_rate = funnel.conversions.get("response_rate", 0)
        if response_rate < 0.3:  # Less than 30%
            insights.append(Insight(
                insight_id="low_response_rate",
                title="Low Response Rate",
                description=f"Only {response_rate*100:.0f}% of applications got a response.",
                severity=InsightSeverity.WARNING,
                metric_name="response_rate",
                metric_value=response_rate,
                benchmark_value=0.5,
                suggested_action="Consider applying to more roles that closely match your skills, or improving your resume's ATS compatibility.",
                expected_impact="Could improve response rate by 20-40%",
                category="quality",
            ))
        
        # Insight 2: Strong interview conversion
        interview_rate = funnel.conversions.get("interview_rate", 0)
        if interview_rate > self.BENCHMARKS["interview_rate"] * 1.5:
            insights.append(Insight(
                insight_id="strong_interview_rate",
                title="Strong Interview Rate",
                description=f"Your interview rate ({interview_rate*100:.0f}%) is {interview_rate/self.BENCHMARKS['interview_rate']:.1f}x above average!",
                severity=InsightSeverity.INFO,
                metric_name="interview_rate",
                metric_value=interview_rate,
                benchmark_value=self.BENCHMARKS["interview_rate"],
                suggested_action="Your targeting is working well. Consider being more selective to save time.",
                category="success",
            ))
        
        # Insight 3: High volume, low quality
        applied = funnel.stages.get(FunnelStage.APPLIED, 0)
        interviewed = funnel.stages.get(FunnelStage.INTERVIEWED, 0)
        if applied > 20 and interviewed < 2:
            insights.append(Insight(
                insight_id="high_volume_low_quality",
                title="High Volume, Low Results",
                description=f"You applied to {applied} jobs but only got {interviewed} interviews.",
                severity=InsightSeverity.SUGGESTION,
                metric_name="interview_rate",
                metric_value=interviewed/applied if applied > 0 else 0,
                suggested_action="Focus on quality over quantity. Apply to fewer, better-matched positions.",
                expected_impact="Less time spent, potentially better results",
                category="strategy",
            ))
        
        # Insight 4: Time efficiency
        if roi.time_saved_vs_manual_hours and roi.time_saved_vs_manual_hours > 5:
            insights.append(Insight(
                insight_id="time_savings",
                title="Time Savings with ARIA",
                description=f"ARIA saved you approximately {roi.time_saved_vs_manual_hours:.1f} hours this month!",
                severity=InsightSeverity.INFO,
                metric_name="time_saved_hours",
                metric_value=roi.time_saved_vs_manual_hours,
                suggested_action="Use the saved time for interview preparation or networking.",
                category="efficiency",
            ))
        
        # Insight 5: Declining trend
        for trend in trends:
            if trend.direction == TrendDirection.DOWN and trend.change_percent < -20:
                insights.append(Insight(
                    insight_id=f"declining_{trend.name.lower().replace(' ', '_')}",
                    title=f"Declining {trend.name}",
                    description=f"{trend.name} dropped {abs(trend.change_percent):.0f}% vs last week.",
                    severity=InsightSeverity.WARNING,
                    metric_name=trend.name,
                    metric_value=trend.current_value,
                    benchmark_value=trend.previous_value,
                    suggested_action="Review recent changes to your approach or profile.",
                    category="trend",
                ))
        
        return insights
    
    def get_platform_roi(self) -> dict[str, dict[str, Any]]:
        """
        Calculate ROI by job platform (LinkedIn, Indeed, etc.).
        """
        outcomes = list(self._tracker.list_all())
        
        by_platform: dict[str, list] = defaultdict(list)
        
        for outcome in outcomes:
            platform = outcome.platform or "Unknown"
            by_platform[platform].append(outcome)
        
        results = {}
        for platform, platform_outcomes in by_platform.items():
            total = len(platform_outcomes)
            interviews = sum(
                1 for o in platform_outcomes
                if o.status in [
                    OutcomeStatus.PHONE_SCREEN,
                    OutcomeStatus.INTERVIEW,
                    OutcomeStatus.FINAL_INTERVIEW,
                    OutcomeStatus.OFFER,
                    OutcomeStatus.ACCEPTED,
                ]
            )
            offers = sum(
                1 for o in platform_outcomes
                if o.status in [OutcomeStatus.OFFER, OutcomeStatus.ACCEPTED]
            )
            
            results[platform] = {
                "total_applications": total,
                "interviews": interviews,
                "offers": offers,
                "interview_rate": interviews / total if total > 0 else 0,
                "offer_rate": offers / total if total > 0 else 0,
            }
        
        return results
    
    def _get_outcomes_in_range(
        self,
        start: datetime,
        end: datetime
    ) -> list[ApplicationOutcome]:
        """Get outcomes within a date range."""
        all_outcomes = list(self._tracker.list_all())
        return [
            o for o in all_outcomes
            if start <= o.applied_at <= end
        ]
    
    def _get_period_start(
        self,
        end_date: datetime,
        period: MetricPeriod
    ) -> datetime:
        """Calculate period start date."""
        if period == MetricPeriod.DAILY:
            return end_date - timedelta(days=1)
        elif period == MetricPeriod.WEEKLY:
            return end_date - timedelta(weeks=1)
        elif period == MetricPeriod.MONTHLY:
            return end_date - timedelta(days=30)
        elif period == MetricPeriod.QUARTERLY:
            return end_date - timedelta(days=90)
        else:
            return datetime.min


_analytics: BIAnalytics | None = None


def get_bi_analytics() -> BIAnalytics:
    global _analytics
    if _analytics is None:
        _analytics = BIAnalytics()
    return _analytics
```

### گام ۹: BI Dashboard API

```
Create BI API endpoints in src/aria/api/routes/analytics.py:

```python
# src/aria/api/routes/analytics.py
"""
API endpoints for Business Intelligence.
"""

from fastapi import APIRouter, Query
from datetime import datetime
from typing import Any

from aria.core.outcomes.analytics import (
    get_bi_analytics,
    MetricPeriod,
    FunnelMetrics,
    ROIMetrics,
    TrendMetric,
    Insight,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/funnel", response_model=dict[str, Any])
async def get_funnel(
    period: MetricPeriod = Query(default=MetricPeriod.MONTHLY),
):
    """Get funnel metrics."""
    analytics = get_bi_analytics()
    funnel = analytics.calculate_funnel(period)
    return funnel.model_dump()


@router.get("/roi", response_model=dict[str, Any])
async def get_roi(
    period: MetricPeriod = Query(default=MetricPeriod.MONTHLY),
):
    """Get ROI metrics."""
    analytics = get_bi_analytics()
    roi = analytics.calculate_roi(period)
    return roi.model_dump()


@router.get("/trends", response_model=list[dict])
async def get_trends():
    """Get trend analysis."""
    analytics = get_bi_analytics()
    trends = analytics.detect_trends()
    return [t.model_dump() for t in trends]


@router.get("/insights", response_model=list[dict])
async def get_insights():
    """Get actionable insights."""
    analytics = get_bi_analytics()
    insights = analytics.generate_insights()
    return [i.model_dump() for i in insights]


@router.get("/platform-roi", response_model=dict[str, dict])
async def get_platform_roi():
    """Get ROI breakdown by platform."""
    analytics = get_bi_analytics()
    return analytics.get_platform_roi()


@router.get("/dashboard", response_model=dict[str, Any])
async def get_dashboard_data():
    """Get all dashboard data in one call."""
    analytics = get_bi_analytics()
    
    return {
        "funnel": analytics.calculate_funnel(MetricPeriod.MONTHLY).model_dump(),
        "roi": analytics.calculate_roi(MetricPeriod.MONTHLY).model_dump(),
        "trends": [t.model_dump() for t in analytics.detect_trends()],
        "insights": [i.model_dump() for i in analytics.generate_insights()],
        "platform_roi": analytics.get_platform_roi(),
        "generated_at": datetime.utcnow().isoformat(),
    }
```

### 🆕 گام ۱۰: Outcome Taxonomy (تفاوت Action با Impact)

#### اصل کلیدی

```
┌─────────────────────────────────────────────────────────────────────────┐
│              Outcome Taxonomy Hierarchy                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ARIA باید تفاوت بین این‌ها رو بدونه:                                    │
│                                                                           │
│  Layer 1: ACTION    = "Apply به job زدم"                                │
│  Layer 2: OUTPUT    = "Application ارسال شد"                             │
│  Layer 3: OUTCOME   = "Interview گرفتم"                                  │
│  Layer 4: IMPACT    = "Offer / تغییر حقوق"                              │
│                                                                           │
│  📌 فقط OUTCOME و IMPACT موفقیت رو تعریف می‌کنن                         │
│                                                                           │
│  سوال کاربر:                                                             │
│  "خب که چی؟ بهتر شدم یا نه؟"                                            │
│                                                                           │
│  این خطرناک‌ترین سوال بدون جواب هست.                                    │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Outcome Taxonomy

```
Create Outcome Taxonomy in src/aria/core/outcomes/taxonomy.py:

```python
# src/aria/core/outcomes/taxonomy.py
"""
Outcome Taxonomy for ARIA.

Distinguishes between actions, outputs, outcomes, and impacts.
Only outcomes define success.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class OutcomeLayer(str, Enum):
    """
    Layers of outcome measurement.
    
    ACTION < OUTPUT < OUTCOME < IMPACT
    """
    ACTION = "action"  # What agent did
    OUTPUT = "output"  # What was produced
    OUTCOME = "outcome"  # What changed for user
    IMPACT = "impact"  # Long-term value


class ActionRecord(BaseModel):
    """Layer 1: What the agent did."""
    action_id: str = Field(default_factory=lambda: str(uuid4()))
    
    action_type: str  # "apply", "match", "scrape"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Context
    task_id: str
    capability_used: str
    
    # Status
    completed: bool = False
    error: str | None = None


class OutputRecord(BaseModel):
    """Layer 2: What was produced."""
    output_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # Link to action
    action_id: str
    
    output_type: str  # "application_submitted", "jobs_found"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Quantifiable output
    quantity: int = 1  # e.g., number of applications
    
    # Details
    details: dict[str, Any] = Field(default_factory=dict)


class OutcomeRecord(BaseModel):
    """Layer 3: What changed for the user."""
    outcome_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # Link to outputs
    output_ids: list[str] = Field(default_factory=list)
    
    outcome_type: str  # "interview", "response", "rejection"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Measurement
    positive: bool = False  # Was this a positive outcome?
    
    # Attribution
    attributed_to: str | None = None  # Which action led to this?
    attribution_confidence: float = 0.5
    
    # Details
    details: dict[str, Any] = Field(default_factory=dict)


class ImpactRecord(BaseModel):
    """Layer 4: Long-term value created."""
    impact_id: str = Field(default_factory=lambda: str(uuid4()))
    
    # Link to outcomes
    outcome_ids: list[str] = Field(default_factory=list)
    
    impact_type: str  # "offer_received", "salary_increase", "career_change"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Quantifiable impact
    monetary_value: float | None = None  # If applicable
    time_saved_minutes: int | None = None
    
    # Significance
    significance: str = "medium"  # low, medium, high, life_changing
    
    # User confirmation
    user_confirmed: bool = False
    
    # Details
    details: dict[str, Any] = Field(default_factory=dict)


class OutcomeTaxonomyTracker:
    """
    Tracks the full hierarchy of outcomes.
    
    Enables answering:
    - "What did ARIA do?" → Actions
    - "What was produced?" → Outputs
    - "Did it help?" → Outcomes
    - "Was it worth it?" → Impacts
    """
    
    def __init__(self):
        self._actions: dict[str, ActionRecord] = {}
        self._outputs: dict[str, OutputRecord] = {}
        self._outcomes: dict[str, OutcomeRecord] = {}
        self._impacts: dict[str, ImpactRecord] = {}
    
    def record_action(
        self,
        action_type: str,
        task_id: str,
        capability_used: str,
        completed: bool = False,
        error: str | None = None
    ) -> ActionRecord:
        """Record an action (Layer 1)."""
        action = ActionRecord(
            action_type=action_type,
            task_id=task_id,
            capability_used=capability_used,
            completed=completed,
            error=error,
        )
        self._actions[action.action_id] = action
        return action
    
    def record_output(
        self,
        action_id: str,
        output_type: str,
        quantity: int = 1,
        **details
    ) -> OutputRecord:
        """Record an output (Layer 2)."""
        output = OutputRecord(
            action_id=action_id,
            output_type=output_type,
            quantity=quantity,
            details=details,
        )
        self._outputs[output.output_id] = output
        return output
    
    def record_outcome(
        self,
        output_ids: list[str],
        outcome_type: str,
        positive: bool,
        attributed_to: str | None = None,
        **details
    ) -> OutcomeRecord:
        """Record an outcome (Layer 3)."""
        outcome = OutcomeRecord(
            output_ids=output_ids,
            outcome_type=outcome_type,
            positive=positive,
            attributed_to=attributed_to,
            details=details,
        )
        self._outcomes[outcome.outcome_id] = outcome
        return outcome
    
    def record_impact(
        self,
        outcome_ids: list[str],
        impact_type: str,
        monetary_value: float | None = None,
        time_saved_minutes: int | None = None,
        significance: str = "medium",
        **details
    ) -> ImpactRecord:
        """Record an impact (Layer 4)."""
        impact = ImpactRecord(
            outcome_ids=outcome_ids,
            impact_type=impact_type,
            monetary_value=monetary_value,
            time_saved_minutes=time_saved_minutes,
            significance=significance,
            details=details,
        )
        self._impacts[impact.impact_id] = impact
        return impact
    
    def get_value_summary(self) -> dict[str, Any]:
        """Get summary of value created."""
        total_actions = len(self._actions)
        completed_actions = sum(1 for a in self._actions.values() if a.completed)
        
        total_outputs = sum(o.quantity for o in self._outputs.values())
        
        positive_outcomes = sum(1 for o in self._outcomes.values() if o.positive)
        total_outcomes = len(self._outcomes)
        
        total_monetary = sum(
            i.monetary_value for i in self._impacts.values() 
            if i.monetary_value
        )
        total_time_saved = sum(
            i.time_saved_minutes for i in self._impacts.values()
            if i.time_saved_minutes
        )
        
        return {
            "actions": {
                "total": total_actions,
                "completed": completed_actions,
                "success_rate": completed_actions / total_actions if total_actions else 0,
            },
            "outputs": {
                "total": total_outputs,
            },
            "outcomes": {
                "total": total_outcomes,
                "positive": positive_outcomes,
                "positive_rate": positive_outcomes / total_outcomes if total_outcomes else 0,
            },
            "impacts": {
                "total": len(self._impacts),
                "monetary_value": total_monetary,
                "time_saved_minutes": total_time_saved,
                "time_saved_hours": round(total_time_saved / 60, 1) if total_time_saved else 0,
            },
        }
    
    def get_attribution_chain(
        self,
        impact_id: str
    ) -> dict[str, list[str]]:
        """Get the full chain from impact back to actions."""
        impact = self._impacts.get(impact_id)
        if not impact:
            return {}
        
        chain = {
            "impact": impact_id,
            "outcomes": impact.outcome_ids,
            "outputs": [],
            "actions": [],
        }
        
        for outcome_id in impact.outcome_ids:
            outcome = self._outcomes.get(outcome_id)
            if outcome:
                chain["outputs"].extend(outcome.output_ids)
        
        for output_id in chain["outputs"]:
            output = self._outputs.get(output_id)
            if output:
                chain["actions"].append(output.action_id)
        
        return chain
```

---

### 🆕 گام ۱۱: Value Narratives (خلاصه ارزش)

#### چرا مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────┐
│              Value Narratives                                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ARIA باید به صورت دوره‌ای خلاصه کنه:                                    │
│                                                                           │
│  • چه کاری انجام داد                                                     │
│  • چی تغییر کرد                                                          │
│  • چی یاد گرفت                                                           │
│  • چی پیشنهاد می‌کنه                                                     │
│                                                                           │
│  📌 این یک Shared Mental Model با کاربر ایجاد می‌کنه                    │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Value Narratives

```
Create Value Narratives in src/aria/core/outcomes/narratives.py:

```python
# src/aria/core/outcomes/narratives.py
"""
Value Narratives for ARIA.

Generates periodic summaries of what ARIA did and what value was created.
Maintains shared mental model with user.
"""

from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field

from aria.core.outcomes.taxonomy import OutcomeTaxonomyTracker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class NarrativePeriod(str, Enum):
    """Period for narrative summary."""
    SESSION = "session"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class NarrativeSection(BaseModel):
    """A section of the narrative."""
    title: str
    content: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    highlights: list[str] = Field(default_factory=list)


class ValueNarrative(BaseModel):
    """A complete value narrative."""
    narrative_id: str
    period: NarrativePeriod
    
    # Timing
    period_start: datetime
    period_end: datetime
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Sections
    summary: str  # One-liner
    what_was_done: NarrativeSection
    what_changed: NarrativeSection
    what_was_learned: NarrativeSection
    what_comes_next: NarrativeSection
    
    # Overall metrics
    overall_metrics: dict[str, Any] = Field(default_factory=dict)


class NarrativeGenerator:
    """
    Generates value narratives from outcome data.
    
    Types of narratives:
    - Session summary (after each session)
    - Daily digest
    - Weekly report
    - Monthly review
    """
    
    def __init__(self, taxonomy_tracker: OutcomeTaxonomyTracker):
        self._tracker = taxonomy_tracker
    
    def generate_narrative(
        self,
        period: NarrativePeriod,
        period_start: datetime,
        period_end: datetime,
        learned_skills: list[str] | None = None,
        suggestions: list[str] | None = None,
    ) -> ValueNarrative:
        """
        Generate a value narrative for a period.
        
        Args:
            period: Type of period
            period_start: Start of period
            period_end: End of period
            learned_skills: Skills learned in period
            suggestions: Next steps suggestions
        """
        # Get metrics
        summary = self._tracker.get_value_summary()
        
        # Generate sections
        what_was_done = self._generate_what_was_done(summary)
        what_changed = self._generate_what_changed(summary)
        what_was_learned = self._generate_what_was_learned(learned_skills or [])
        what_comes_next = self._generate_what_comes_next(suggestions or [])
        
        # Create one-liner summary
        one_liner = self._generate_one_liner(summary, period)
        
        return ValueNarrative(
            narrative_id=f"{period.value}_{period_start.isoformat()[:10]}",
            period=period,
            period_start=period_start,
            period_end=period_end,
            summary=one_liner,
            what_was_done=what_was_done,
            what_changed=what_changed,
            what_was_learned=what_was_learned,
            what_comes_next=what_comes_next,
            overall_metrics=summary,
        )
    
    def _generate_what_was_done(
        self,
        summary: dict[str, Any]
    ) -> NarrativeSection:
        """Generate 'What ARIA Did' section."""
        actions = summary.get("actions", {})
        outputs = summary.get("outputs", {})
        
        content = f"""
در این دوره، {actions.get('total', 0)} اقدام انجام شد 
که {actions.get('completed', 0)} مورد با موفقیت تکمیل شدند.
در مجموع {outputs.get('total', 0)} خروجی تولید شد.
        """.strip()
        
        return NarrativeSection(
            title="📋 چه کارهایی انجام شد",
            content=content,
            metrics={
                "total_actions": actions.get("total", 0),
                "success_rate": f"{actions.get('success_rate', 0) * 100:.0f}%",
            },
            highlights=[
                f"✅ {actions.get('completed', 0)} اقدام موفق",
            ] if actions.get('completed', 0) > 0 else [],
        )
    
    def _generate_what_changed(
        self,
        summary: dict[str, Any]
    ) -> NarrativeSection:
        """Generate 'What Changed' section."""
        outcomes = summary.get("outcomes", {})
        impacts = summary.get("impacts", {})
        
        content = f"""
از {outcomes.get('total', 0)} نتیجه، {outcomes.get('positive', 0)} مورد مثبت بودند.
        """.strip()
        
        highlights = []
        if impacts.get("time_saved_hours", 0) > 0:
            highlights.append(
                f"⏱️ {impacts.get('time_saved_hours', 0)} ساعت زمان ذخیره شد"
            )
        if impacts.get("monetary_value", 0) > 0:
            highlights.append(
                f"💰 ارزش مالی: ${impacts.get('monetary_value', 0):,.0f}"
            )
        
        return NarrativeSection(
            title="📈 چه چیزی تغییر کرد",
            content=content,
            metrics={
                "positive_outcomes": outcomes.get("positive", 0),
                "positive_rate": f"{outcomes.get('positive_rate', 0) * 100:.0f}%",
            },
            highlights=highlights,
        )
    
    def _generate_what_was_learned(
        self,
        learned_skills: list[str]
    ) -> NarrativeSection:
        """Generate 'What Was Learned' section."""
        if not learned_skills:
            content = "هیچ skill جدیدی در این دوره یاد گرفته نشد."
            highlights = []
        else:
            content = f"در این دوره، {len(learned_skills)} skill جدید یاد گرفته شد."
            highlights = [f"🎓 {skill}" for skill in learned_skills[:5]]
        
        return NarrativeSection(
            title="🧠 چه چیزی یاد گرفته شد",
            content=content,
            metrics={"skills_learned": len(learned_skills)},
            highlights=highlights,
        )
    
    def _generate_what_comes_next(
        self,
        suggestions: list[str]
    ) -> NarrativeSection:
        """Generate 'What Comes Next' section."""
        if not suggestions:
            content = "پیشنهادی برای قدم بعدی وجود ندارد."
            highlights = []
        else:
            content = f"برای بهبود نتایج، {len(suggestions)} پیشنهاد وجود دارد."
            highlights = [f"💡 {s}" for s in suggestions[:5]]
        
        return NarrativeSection(
            title="🎯 قدم‌های بعدی",
            content=content,
            metrics={"suggestions_count": len(suggestions)},
            highlights=highlights,
        )
    
    def _generate_one_liner(
        self,
        summary: dict[str, Any],
        period: NarrativePeriod
    ) -> str:
        """Generate one-line summary."""
        actions = summary.get("actions", {})
        outcomes = summary.get("outcomes", {})
        
        period_name = {
            NarrativePeriod.SESSION: "این جلسه",
            NarrativePeriod.DAILY: "امروز",
            NarrativePeriod.WEEKLY: "این هفته",
            NarrativePeriod.MONTHLY: "این ماه",
        }.get(period, "اخیراً")
        
        return (
            f"{period_name}: {actions.get('completed', 0)} اقدام موفق، "
            f"{outcomes.get('positive', 0)} نتیجه مثبت"
        )


# API for easy use
async def generate_session_narrative(
    taxonomy_tracker: OutcomeTaxonomyTracker,
    session_start: datetime,
    learned_skills: list[str] | None = None,
) -> ValueNarrative:
    """Generate narrative for current session."""
    generator = NarrativeGenerator(taxonomy_tracker)
    return generator.generate_narrative(
        period=NarrativePeriod.SESSION,
        period_start=session_start,
        period_end=datetime.utcnow(),
        learned_skills=learned_skills,
    )
```

---

### گام ۱۲: BI Configuration

```yaml
# config/analytics.yaml
analytics:
  enabled: true
  
  # Funnel stages
  funnel:
    stages:
      - viewed
      - matched
      - applied
      - responded
      - interviewed
      - offered
      - accepted
  
  # Benchmarks (industry averages)
  benchmarks:
    interview_rate: 0.10  # 10%
    offer_rate: 0.30  # 30% of interviews
    accept_rate: 0.80  # 80% of offers
    avg_time_to_response_days: 14
    avg_applications_per_week: 10
    manual_time_per_application_minutes: 20
  
  # Insight thresholds
  insights:
    low_response_rate_threshold: 0.30
    high_interview_rate_multiplier: 1.5
    high_volume_threshold: 20
    significant_change_percent: 20
    
    # Categories
    categories:
      - quality
      - success
      - strategy
      - efficiency
      - trend
  
  # Dashboard refresh
  dashboard:
    auto_refresh_minutes: 60
    cache_ttl_minutes: 15
  
  # Reports
  reports:
    include_in_weekly: true
    include_in_monthly: true
    email_insights: false
  
  # 🆕 Value Narratives
  narratives:
    enabled: true
    generate_session_summary: true
    generate_daily_digest: true
    generate_weekly_report: true
    generate_monthly_review: true

  # 🆕 Success Prediction
  prediction:
    enabled: true
    model_type: "gradient_boosting"  # gradient_boosting, random_forest, neural
    features:
      - skill_match_score
      - experience_match
      - company_response_history
      - job_freshness_days
      - competition_level
      - resume_keyword_match
      - platform_success_rate
    retrain_after_outcomes: 50
    min_training_samples: 100

  # 🆕 Market Salary Data
  salary:
    enabled: true
    data_source: "local"  # local, api, hybrid
    cache_ttl_days: 7
    providers:
      - type: "local"
        path: "data/salary_data.json"
      # - type: "api"
      #   url: "https://api.salary.example.com"
      #   api_key: ${SALARY_API_KEY:}
```

---

### 🆕 گام ۱۲: Success Prediction Model (پیش‌بینی موفقیت)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       Success Prediction Model                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  سوال کاربر:                                                                │
│    "آیا این job ارزش apply کردن داره؟"                                     │
│                                                                             │
│  ❌ بدون Prediction:                                                        │
│     "نمی‌دونم، امتحان کن ببین چی میشه"                                     │
│                                                                             │
│  ✅ با Prediction:                                                          │
│     "احتمال interview: 35% (بالاتر از میانگین)"                            │
│     "دلایل: skill match خوب، شرکت responsive"                              │
│                                                                             │
│  Features برای پیش‌بینی:                                                    │
│    1. Skill match score (چقدر skills match دارن)                           │
│    2. Experience match (سال‌های تجربه)                                      │
│    3. Company response history (این شرکت قبلاً چطور بوده)                  │
│    4. Job freshness (چند روزه post شده)                                    │
│    5. Competition level (چند نفر apply کردن)                               │
│    6. Platform success rate (LinkedIn vs Indeed)                           │
│    7. Resume keyword match (ATS compatibility)                             │
│                                                                             │
│  Model: Gradient Boosting (XGBoost/LightGBM)                               │
│    • Interpretable (feature importance)                                     │
│    • Works with small datasets                                              │
│    • Fast inference                                                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Success Prediction

```
Create Success Prediction Model in src/aria/core/outcomes/prediction.py:

Goal:
ML-based success prediction for job applications to help users prioritize.

Requirements:
1. PredictionFeatures:
   - skill_match_score: float (0-1)
   - experience_years_match: float (-5 to +10, delta from required)
   - company_response_rate: float (0-1, from historical data)
   - job_freshness_days: int
   - competition_level: str (low, medium, high)
   - resume_keyword_match: float (0-1)
   - platform: str (linkedin, indeed, etc)
   - job_type: str (full-time, contract, etc)
   - remote_match: bool

2. PredictionResult:
   - interview_probability: float (0-1)
   - offer_probability: float (0-1)
   - confidence: float (how sure the model is)
   - top_factors: list of (factor, contribution)
   - recommendation: str (apply, consider, skip)
   - explanation: str (human-readable)

3. SuccessPredictionModel:
   - train(historical_outcomes) → fit model
   - predict(features) → PredictionResult
   - get_feature_importance() → dict
   - save_model(path) / load_model(path)
   - needs_retraining() → bool (based on new data)

4. FeatureExtractor:
   - extract_features(job_posting, user_profile) → PredictionFeatures
   - normalize_features(features) → normalized features
   - get_feature_names() → list

5. Training Pipeline:
   - collect_training_data() → from OutcomeTracker
   - prepare_dataset() → X, y
   - cross_validate() → metrics
   - retrain_if_needed()

6. Model Selection:
   - Gradient Boosting (default, interpretable)
   - Fallback to heuristics if insufficient data

Context:
- Uses scikit-learn, xgboost/lightgbm optional
- Integrates with OutcomeTracker (Phase 23)
- Minimum 100 samples for training
- Graceful fallback to rule-based scoring

Code style:
- Python 3.11+, scikit-learn conventions
- Full type hints
- Model serialization with joblib
```

```python
# src/aria/core/outcomes/prediction.py
"""
Success Prediction Model for ARIA.

ML-based prediction of job application success to help prioritize applications.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Recommendation(str, Enum):
    """Application recommendation."""
    
    STRONG_APPLY = "strong_apply"   # High probability, definitely apply
    APPLY = "apply"                  # Good probability
    CONSIDER = "consider"            # Moderate, depends on priorities
    SKIP = "skip"                    # Low probability, not worth time


class CompetitionLevel(str, Enum):
    """Job competition level."""
    
    LOW = "low"       # < 50 applicants
    MEDIUM = "medium" # 50-200 applicants
    HIGH = "high"     # > 200 applicants
    UNKNOWN = "unknown"


class PredictionFeatures(BaseModel):
    """Features for success prediction."""
    
    # Core matching
    skill_match_score: float = Field(ge=0, le=1)
    experience_years_delta: float  # Years above/below requirement
    resume_keyword_match: float = Field(ge=0, le=1)
    
    # Company factors
    company_response_rate: float = Field(ge=0, le=1, default=0.5)
    company_size: str = "medium"  # startup, small, medium, large, enterprise
    
    # Job factors
    job_freshness_days: int = 0
    competition_level: CompetitionLevel = CompetitionLevel.UNKNOWN
    job_type: str = "full-time"
    is_remote_match: bool = True
    salary_in_range: bool = True
    
    # Platform
    platform: str = "linkedin"
    
    # User history with similar jobs
    similar_job_success_rate: float = Field(ge=0, le=1, default=0.5)
    
    def to_array(self) -> np.ndarray:
        """Convert to numpy array for model input."""
        competition_map = {
            CompetitionLevel.LOW: 0.2,
            CompetitionLevel.MEDIUM: 0.5,
            CompetitionLevel.HIGH: 0.8,
            CompetitionLevel.UNKNOWN: 0.5,
        }
        
        company_size_map = {
            "startup": 0.2,
            "small": 0.4,
            "medium": 0.6,
            "large": 0.8,
            "enterprise": 1.0,
        }
        
        platform_map = {
            "linkedin": 0.6,
            "indeed": 0.4,
            "glassdoor": 0.5,
            "company_website": 0.7,
            "other": 0.5,
        }
        
        return np.array([
            self.skill_match_score,
            self.experience_years_delta / 10,  # Normalize
            self.resume_keyword_match,
            self.company_response_rate,
            company_size_map.get(self.company_size, 0.5),
            min(self.job_freshness_days / 30, 1.0),  # Normalize to 1 month
            competition_map.get(self.competition_level, 0.5),
            1.0 if self.is_remote_match else 0.0,
            1.0 if self.salary_in_range else 0.0,
            platform_map.get(self.platform, 0.5),
            self.similar_job_success_rate,
        ])
    
    @classmethod
    def feature_names(cls) -> list[str]:
        """Get feature names for interpretability."""
        return [
            "skill_match",
            "experience_delta",
            "keyword_match",
            "company_response",
            "company_size",
            "job_freshness",
            "competition",
            "remote_match",
            "salary_match",
            "platform",
            "similar_success",
        ]


@dataclass
class PredictionResult:
    """Result of success prediction."""
    
    interview_probability: float
    offer_probability: float
    confidence: float
    
    recommendation: Recommendation
    explanation: str
    
    top_factors: list[tuple[str, float]] = field(default_factory=list)
    
    # For debugging
    features_used: PredictionFeatures | None = None
    model_version: str = "1.0"
    
    @property
    def interview_percent(self) -> int:
        """Interview probability as percentage."""
        return int(self.interview_probability * 100)
    
    @property
    def offer_percent(self) -> int:
        """Offer probability as percentage."""
        return int(self.offer_probability * 100)


class SuccessPredictionModel:
    """
    ML model for predicting job application success.
    
    Uses Gradient Boosting for interpretable predictions.
    Falls back to rule-based scoring if insufficient training data.
    """
    
    MIN_TRAINING_SAMPLES = 100
    MODEL_PATH = Path("data/models/success_predictor.joblib")
    
    def __init__(self) -> None:
        self._model: Any = None
        self._is_trained = False
        self._feature_importance: dict[str, float] = {}
        self._training_samples = 0
        self._last_trained: datetime | None = None
    
    def train(
        self,
        features_list: list[PredictionFeatures],
        outcomes: list[bool],  # True = got interview
    ) -> dict[str, float]:
        """
        Train the prediction model.
        
        Args:
            features_list: List of feature sets
            outcomes: Corresponding interview outcomes
        
        Returns:
            Training metrics (accuracy, precision, recall, f1)
        """
        if len(features_list) < self.MIN_TRAINING_SAMPLES:
            logger.warning(
                f"Only {len(features_list)} samples, "
                f"need {self.MIN_TRAINING_SAMPLES} for training"
            )
            return {}
        
        # Prepare data
        X = np.array([f.to_array() for f in features_list])
        y = np.array(outcomes, dtype=int)
        
        try:
            # Try XGBoost first
            from xgboost import XGBClassifier
            
            self._model = XGBClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42,
                use_label_encoder=False,
                eval_metric='logloss',
            )
            
        except ImportError:
            # Fall back to sklearn
            from sklearn.ensemble import GradientBoostingClassifier
            
            self._model = GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42,
            )
        
        # Cross-validation
        from sklearn.model_selection import cross_val_score
        
        cv_scores = cross_val_score(self._model, X, y, cv=5, scoring='f1')
        
        # Train on full data
        self._model.fit(X, y)
        
        # Extract feature importance
        feature_names = PredictionFeatures.feature_names()
        importances = self._model.feature_importances_
        self._feature_importance = dict(zip(feature_names, importances))
        
        self._is_trained = True
        self._training_samples = len(features_list)
        self._last_trained = datetime.utcnow()
        
        metrics = {
            "f1_mean": float(np.mean(cv_scores)),
            "f1_std": float(np.std(cv_scores)),
            "samples": len(features_list),
        }
        
        logger.info(f"Model trained: F1={metrics['f1_mean']:.3f} (±{metrics['f1_std']:.3f})")
        
        return metrics
    
    def predict(self, features: PredictionFeatures) -> PredictionResult:
        """
        Predict success probability for a job application.
        
        Args:
            features: Features extracted from job posting
        
        Returns:
            PredictionResult with probabilities and recommendation
        """
        if not self._is_trained:
            return self._rule_based_predict(features)
        
        X = features.to_array().reshape(1, -1)
        
        # Get probability
        proba = self._model.predict_proba(X)[0]
        interview_prob = proba[1] if len(proba) > 1 else proba[0]
        
        # Estimate offer probability (typically 30% of interviews)
        offer_prob = interview_prob * 0.30
        
        # Get confidence based on feature values
        confidence = self._calculate_confidence(features)
        
        # Get top contributing factors
        top_factors = self._get_top_factors(features)
        
        # Determine recommendation
        recommendation = self._get_recommendation(interview_prob, confidence)
        
        # Generate explanation
        explanation = self._generate_explanation(
            interview_prob, top_factors, recommendation
        )
        
        return PredictionResult(
            interview_probability=interview_prob,
            offer_probability=offer_prob,
            confidence=confidence,
            recommendation=recommendation,
            explanation=explanation,
            top_factors=top_factors,
            features_used=features,
        )
    
    def get_feature_importance(self) -> dict[str, float]:
        """Get feature importance from trained model."""
        return dict(self._feature_importance)
    
    def save_model(self, path: Path | None = None) -> None:
        """Save trained model to disk."""
        path = path or self.MODEL_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        
        import joblib
        joblib.dump({
            "model": self._model,
            "feature_importance": self._feature_importance,
            "training_samples": self._training_samples,
            "last_trained": self._last_trained,
        }, path)
        
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: Path | None = None) -> bool:
        """Load model from disk."""
        path = path or self.MODEL_PATH
        
        if not path.exists():
            logger.warning(f"Model not found at {path}")
            return False
        
        try:
            import joblib
            data = joblib.load(path)
            
            self._model = data["model"]
            self._feature_importance = data["feature_importance"]
            self._training_samples = data["training_samples"]
            self._last_trained = data["last_trained"]
            self._is_trained = True
            
            logger.info(f"Model loaded from {path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def needs_retraining(self, new_outcomes_count: int) -> bool:
        """Check if model needs retraining based on new data."""
        if not self._is_trained:
            return new_outcomes_count >= self.MIN_TRAINING_SAMPLES
        
        # Retrain if 50% more data available
        return new_outcomes_count > self._training_samples * 0.5
    
    def _rule_based_predict(self, features: PredictionFeatures) -> PredictionResult:
        """Fallback rule-based prediction when model not trained."""
        # Simple weighted scoring
        score = (
            features.skill_match_score * 0.30 +
            features.resume_keyword_match * 0.20 +
            features.company_response_rate * 0.15 +
            (1.0 if features.is_remote_match else 0.5) * 0.10 +
            (1.0 if features.salary_in_range else 0.5) * 0.10 +
            max(0, 1 - features.job_freshness_days / 30) * 0.10 +
            features.similar_job_success_rate * 0.05
        )
        
        # Adjust for competition
        if features.competition_level == CompetitionLevel.HIGH:
            score *= 0.7
        elif features.competition_level == CompetitionLevel.LOW:
            score *= 1.2
        
        interview_prob = min(1.0, max(0.0, score))
        offer_prob = interview_prob * 0.30
        
        recommendation = self._get_recommendation(interview_prob, confidence=0.5)
        
        return PredictionResult(
            interview_probability=interview_prob,
            offer_probability=offer_prob,
            confidence=0.5,  # Low confidence for rule-based
            recommendation=recommendation,
            explanation=f"Based on rules (insufficient training data). Skill match is the primary factor.",
            top_factors=[
                ("skill_match", features.skill_match_score),
                ("keyword_match", features.resume_keyword_match),
            ],
            features_used=features,
            model_version="rule-based",
        )
    
    def _calculate_confidence(self, features: PredictionFeatures) -> float:
        """Calculate prediction confidence."""
        # Higher confidence when we have more information
        known_factors = sum([
            features.company_response_rate != 0.5,
            features.competition_level != CompetitionLevel.UNKNOWN,
            features.similar_job_success_rate != 0.5,
        ])
        
        base_confidence = 0.6 + (known_factors * 0.1)
        return min(0.95, base_confidence)
    
    def _get_top_factors(
        self,
        features: PredictionFeatures,
    ) -> list[tuple[str, float]]:
        """Get top contributing factors for this prediction."""
        if not self._feature_importance:
            return []
        
        feature_values = dict(zip(
            PredictionFeatures.feature_names(),
            features.to_array()
        ))
        
        # Calculate contribution = importance * value
        contributions = [
            (name, self._feature_importance.get(name, 0) * value)
            for name, value in feature_values.items()
        ]
        
        # Sort by absolute contribution
        contributions.sort(key=lambda x: abs(x[1]), reverse=True)
        
        return contributions[:5]
    
    def _get_recommendation(
        self,
        interview_prob: float,
        confidence: float,
    ) -> Recommendation:
        """Determine recommendation based on probability."""
        adjusted_prob = interview_prob * confidence
        
        if adjusted_prob >= 0.4:
            return Recommendation.STRONG_APPLY
        elif adjusted_prob >= 0.25:
            return Recommendation.APPLY
        elif adjusted_prob >= 0.15:
            return Recommendation.CONSIDER
        else:
            return Recommendation.SKIP
    
    def _generate_explanation(
        self,
        interview_prob: float,
        top_factors: list[tuple[str, float]],
        recommendation: Recommendation,
    ) -> str:
        """Generate human-readable explanation."""
        factor_names = {
            "skill_match": "تطابق مهارت‌ها",
            "experience_delta": "تجربه",
            "keyword_match": "کلمات کلیدی رزومه",
            "company_response": "نرخ پاسخ شرکت",
            "company_size": "اندازه شرکت",
            "job_freshness": "تازگی آگهی",
            "competition": "سطح رقابت",
            "remote_match": "تطابق Remote",
            "salary_match": "تطابق حقوق",
            "platform": "پلتفرم",
            "similar_success": "موفقیت قبلی مشابه",
        }
        
        prob_percent = int(interview_prob * 100)
        
        positive_factors = [f for f, v in top_factors if v > 0.1][:3]
        factor_text = ", ".join(
            factor_names.get(f, f) for f in positive_factors
        )
        
        rec_text = {
            Recommendation.STRONG_APPLY: "قویاً توصیه می‌شود",
            Recommendation.APPLY: "توصیه می‌شود",
            Recommendation.CONSIDER: "قابل بررسی",
            Recommendation.SKIP: "اولویت پایین",
        }[recommendation]
        
        return f"احتمال مصاحبه: {prob_percent}%. {rec_text}. عوامل مثبت: {factor_text}."


# ─────────────────────────────────────────────────────────────────────────────
# Singleton
# ─────────────────────────────────────────────────────────────────────────────

_model: SuccessPredictionModel | None = None


def get_success_predictor() -> SuccessPredictionModel:
    global _model
    if _model is None:
        _model = SuccessPredictionModel()
        _model.load_model()  # Try to load existing model
    return _model
```

---

### 🆕 گام ۱۳: Market Salary Data (داده‌های حقوق بازار)

#### چرا این مهم است؟

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Market Salary Data                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  سوال کاربر:                                                                │
│    "با این skill ها چقدر می‌تونم بگیرم؟"                                   │
│    "این حقوق پیشنهادی خوبه؟"                                                │
│                                                                             │
│  نیاز:                                                                      │
│    • داده‌های حقوق به تفکیک:                                                │
│      - Skill / Role                                                         │
│      - Experience level                                                     │
│      - Location                                                             │
│      - Company size                                                         │
│    • Percentiles (25th, 50th, 75th, 90th)                                  │
│    • Trend over time                                                        │
│                                                                             │
│  منابع داده:                                                                │
│    • Local dataset (bundled)                                                │
│    • External APIs (Glassdoor, Levels.fyi, etc.)                           │
│    • User-reported (anonymous, aggregated)                                  │
│                                                                             │
│  Privacy: هیچ داده فردی کاربر share نمی‌شود                                 │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### پرامپت Codex برای Market Salary Data

```
Create Market Salary Data in src/aria/core/outcomes/salary.py:

Goal:
Salary insights based on market data to help users evaluate offers and set expectations.

Requirements:
1. SalaryRange:
   - min, max, median
   - percentiles: p25, p50, p75, p90
   - currency
   - period: hourly, monthly, yearly

2. SalaryQuery:
   - role: str
   - skills: list[str]
   - experience_years: int
   - location: str (city, country, or "remote")
   - company_size: str

3. SalaryInsight:
   - range: SalaryRange
   - your_position: str (below_market, at_market, above_market)
   - comparison_text: str
   - top_paying_skills: list[(skill, premium_percent)]
   - trend: str (increasing, stable, decreasing)
   - data_freshness: datetime
   - sample_size: int

4. SalaryDataProvider (interface):
   - get_salary_range(query) → SalaryRange
   - get_skills_premium(skills, base_role) → dict[skill, premium]
   - get_trend(role, location, months) → TrendData

5. LocalSalaryProvider:
   - Load from bundled JSON/CSV
   - Interpolate for missing combinations
   - Update from external sources periodically

6. SalaryService:
   - evaluate_offer(salary, query) → SalaryInsight
   - suggest_target(query) → SalaryRange
   - get_negotiation_tips(insight) → list[str]

7. Data Privacy:
   - No user salary data stored
   - All queries are local
   - Aggregated data only

Context:
- Local-first (works offline)
- Bundled dataset for common roles
- Optional API integration (disabled by default)
- Currency conversion support

Code style:
- Python 3.11+, Pydantic
- Full type hints
- Privacy-conscious design
```

```python
# src/aria/core/outcomes/salary.py
"""
Market Salary Data for ARIA.

Provides salary insights based on market data for offer evaluation.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SalaryPeriod(str, Enum):
    """Salary period."""
    
    HOURLY = "hourly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class MarketPosition(str, Enum):
    """Position relative to market."""
    
    WELL_BELOW = "well_below"   # < P25
    BELOW = "below"             # P25-P50
    AT_MARKET = "at_market"     # P50-P75
    ABOVE = "above"             # P75-P90
    WELL_ABOVE = "well_above"   # > P90


class SalaryTrend(str, Enum):
    """Salary trend direction."""
    
    INCREASING = "increasing"   # > 5% YoY
    STABLE = "stable"           # -2% to +5%
    DECREASING = "decreasing"   # < -2%


class SalaryRange(BaseModel):
    """Salary range with percentiles."""
    
    min: float
    max: float
    median: float
    
    p25: float  # 25th percentile
    p50: float  # 50th percentile (median)
    p75: float  # 75th percentile
    p90: float  # 90th percentile
    
    currency: str = "USD"
    period: SalaryPeriod = SalaryPeriod.YEARLY
    
    def to_yearly(self) -> "SalaryRange":
        """Convert to yearly salary."""
        if self.period == SalaryPeriod.YEARLY:
            return self
        
        multiplier = {
            SalaryPeriod.HOURLY: 2080,  # 40 hours * 52 weeks
            SalaryPeriod.MONTHLY: 12,
        }[self.period]
        
        return SalaryRange(
            min=self.min * multiplier,
            max=self.max * multiplier,
            median=self.median * multiplier,
            p25=self.p25 * multiplier,
            p50=self.p50 * multiplier,
            p75=self.p75 * multiplier,
            p90=self.p90 * multiplier,
            currency=self.currency,
            period=SalaryPeriod.YEARLY,
        )
    
    def format(self) -> str:
        """Format as human-readable string."""
        period_text = {
            SalaryPeriod.YEARLY: "/year",
            SalaryPeriod.MONTHLY: "/month",
            SalaryPeriod.HOURLY: "/hour",
        }[self.period]
        
        return f"${self.p50:,.0f}{period_text} (range: ${self.p25:,.0f} - ${self.p75:,.0f})"


class SalaryQuery(BaseModel):
    """Query parameters for salary lookup."""
    
    role: str                           # e.g., "Software Engineer"
    skills: list[str] = []              # e.g., ["Python", "AWS"]
    experience_years: int = 3
    location: str = "United States"     # Country, city, or "remote"
    company_size: str = "medium"        # startup, small, medium, large, enterprise
    
    def normalize(self) -> "SalaryQuery":
        """Normalize query for matching."""
        return SalaryQuery(
            role=self.role.lower().strip(),
            skills=[s.lower().strip() for s in self.skills],
            experience_years=max(0, min(30, self.experience_years)),
            location=self.location.lower().strip(),
            company_size=self.company_size.lower().strip(),
        )


@dataclass
class SalaryInsight:
    """Comprehensive salary insight."""
    
    query: SalaryQuery
    range: SalaryRange
    
    # Position analysis
    your_position: MarketPosition
    position_percentile: float  # 0-100, where user's salary falls
    
    # Comparison
    comparison_text: str
    
    # Skill premiums
    top_paying_skills: list[tuple[str, float]]  # (skill, premium_percent)
    
    # Trend
    trend: SalaryTrend
    trend_percent: float  # YoY change
    
    # Data quality
    data_freshness: datetime
    sample_size: int
    confidence: float  # 0-1, how reliable is this data
    
    def get_negotiation_tips(self) -> list[str]:
        """Get negotiation tips based on insight."""
        tips = []
        
        if self.your_position in (MarketPosition.WELL_BELOW, MarketPosition.BELOW):
            tips.append(
                f"Your salary is below market ({self.position_percentile:.0f}th percentile). "
                f"Consider negotiating up to ${self.range.p50:,.0f}."
            )
        
        if self.top_paying_skills:
            top_skill, premium = self.top_paying_skills[0]
            tips.append(
                f"Highlighting {top_skill} skills could add +{premium:.0f}% to your offer."
            )
        
        if self.trend == SalaryTrend.INCREASING:
            tips.append(
                f"Salaries for this role are trending up ({self.trend_percent:+.1f}% YoY). "
                f"Good time to negotiate."
            )
        
        return tips


class SalaryDataProvider:
    """Base class for salary data providers."""
    
    def get_salary_range(self, query: SalaryQuery) -> SalaryRange | None:
        """Get salary range for query."""
        raise NotImplementedError
    
    def get_skills_premium(
        self,
        skills: list[str],
        base_role: str,
    ) -> dict[str, float]:
        """Get premium percentage for each skill."""
        raise NotImplementedError


class LocalSalaryProvider(SalaryDataProvider):
    """
    Local salary data provider using bundled dataset.
    """
    
    DEFAULT_DATA_PATH = Path("data/salary_data.json")
    
    def __init__(self, data_path: Path | None = None) -> None:
        self._data_path = data_path or self.DEFAULT_DATA_PATH
        self._data: dict[str, Any] = {}
        self._skills_premium: dict[str, float] = {}
        self._loaded = False
    
    def load(self) -> bool:
        """Load salary data from file."""
        if not self._data_path.exists():
            logger.warning(f"Salary data not found at {self._data_path}")
            self._create_default_data()
            return True
        
        try:
            with open(self._data_path) as f:
                raw_data = json.load(f)
            
            self._data = raw_data.get("roles", {})
            self._skills_premium = raw_data.get("skill_premiums", {})
            self._loaded = True
            
            logger.info(f"Loaded salary data: {len(self._data)} roles")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load salary data: {e}")
            return False
    
    def get_salary_range(self, query: SalaryQuery) -> SalaryRange | None:
        """Get salary range for query."""
        if not self._loaded:
            self.load()
        
        query = query.normalize()
        
        # Find matching role
        role_data = self._find_role_data(query.role)
        if not role_data:
            return None
        
        # Get base salary
        base = role_data.get("base", {})
        
        # Adjust for experience
        exp_multiplier = self._get_experience_multiplier(
            query.experience_years,
            role_data.get("experience_curve", {})
        )
        
        # Adjust for location
        location_multiplier = self._get_location_multiplier(
            query.location,
            role_data.get("location_factors", {})
        )
        
        # Adjust for company size
        size_multiplier = self._get_size_multiplier(query.company_size)
        
        # Calculate adjusted values
        multiplier = exp_multiplier * location_multiplier * size_multiplier
        
        return SalaryRange(
            min=base.get("min", 50000) * multiplier,
            max=base.get("max", 150000) * multiplier,
            median=base.get("median", 80000) * multiplier,
            p25=base.get("p25", 65000) * multiplier,
            p50=base.get("p50", 80000) * multiplier,
            p75=base.get("p75", 100000) * multiplier,
            p90=base.get("p90", 130000) * multiplier,
            currency="USD",
            period=SalaryPeriod.YEARLY,
        )
    
    def get_skills_premium(
        self,
        skills: list[str],
        base_role: str,
    ) -> dict[str, float]:
        """Get premium percentage for each skill."""
        if not self._loaded:
            self.load()
        
        premiums = {}
        for skill in skills:
            skill_lower = skill.lower()
            if skill_lower in self._skills_premium:
                premiums[skill] = self._skills_premium[skill_lower]
        
        return premiums
    
    def _find_role_data(self, role: str) -> dict | None:
        """Find role data with fuzzy matching."""
        # Exact match
        if role in self._data:
            return self._data[role]
        
        # Partial match
        for key, data in self._data.items():
            if role in key or key in role:
                return data
        
        # Check aliases
        for key, data in self._data.items():
            aliases = data.get("aliases", [])
            if role in [a.lower() for a in aliases]:
                return data
        
        return None
    
    def _get_experience_multiplier(
        self,
        years: int,
        curve: dict[str, float],
    ) -> float:
        """Get multiplier based on experience."""
        if not curve:
            # Default curve
            curve = {
                "0": 0.7,
                "2": 0.85,
                "5": 1.0,
                "10": 1.3,
                "15": 1.5,
                "20": 1.6,
            }
        
        # Linear interpolation
        sorted_years = sorted((int(k), v) for k, v in curve.items())
        
        for i, (y, m) in enumerate(sorted_years):
            if years <= y:
                if i == 0:
                    return m
                prev_y, prev_m = sorted_years[i - 1]
                ratio = (years - prev_y) / (y - prev_y)
                return prev_m + ratio * (m - prev_m)
        
        # Beyond max years
        return sorted_years[-1][1]
    
    def _get_location_multiplier(
        self,
        location: str,
        factors: dict[str, float],
    ) -> float:
        """Get multiplier based on location."""
        default_factors = {
            "san francisco": 1.4,
            "new york": 1.3,
            "seattle": 1.25,
            "los angeles": 1.15,
            "austin": 1.05,
            "united states": 1.0,
            "remote": 0.95,
            "canada": 0.85,
            "united kingdom": 0.9,
            "germany": 0.85,
            "netherlands": 0.85,
            "india": 0.35,
        }
        
        all_factors = {**default_factors, **factors}
        
        location_lower = location.lower()
        
        # Exact match
        if location_lower in all_factors:
            return all_factors[location_lower]
        
        # Partial match
        for loc, factor in all_factors.items():
            if loc in location_lower or location_lower in loc:
                return factor
        
        return 1.0  # Default
    
    def _get_size_multiplier(self, size: str) -> float:
        """Get multiplier based on company size."""
        return {
            "startup": 0.85,
            "small": 0.9,
            "medium": 1.0,
            "large": 1.1,
            "enterprise": 1.15,
        }.get(size, 1.0)
    
    def _create_default_data(self) -> None:
        """Create default salary data."""
        default_data = {
            "roles": {
                "software engineer": {
                    "aliases": ["developer", "programmer", "swe"],
                    "base": {
                        "min": 70000,
                        "max": 200000,
                        "median": 110000,
                        "p25": 85000,
                        "p50": 110000,
                        "p75": 145000,
                        "p90": 180000,
                    },
                    "experience_curve": {
                        "0": 0.7,
                        "2": 0.85,
                        "5": 1.0,
                        "10": 1.35,
                        "15": 1.55,
                    },
                },
                "data scientist": {
                    "aliases": ["ml engineer", "machine learning engineer"],
                    "base": {
                        "min": 80000,
                        "max": 220000,
                        "median": 130000,
                        "p25": 100000,
                        "p50": 130000,
                        "p75": 165000,
                        "p90": 200000,
                    },
                },
                "product manager": {
                    "aliases": ["pm", "product owner"],
                    "base": {
                        "min": 85000,
                        "max": 200000,
                        "median": 125000,
                        "p25": 100000,
                        "p50": 125000,
                        "p75": 155000,
                        "p90": 185000,
                    },
                },
            },
            "skill_premiums": {
                "python": 5,
                "aws": 10,
                "kubernetes": 15,
                "machine learning": 15,
                "rust": 20,
                "go": 12,
                "react": 5,
                "typescript": 8,
                "system design": 10,
            },
            "updated_at": datetime.utcnow().isoformat(),
        }
        
        self._data = default_data["roles"]
        self._skills_premium = default_data["skill_premiums"]
        self._loaded = True
        
        # Save default data
        try:
            self._data_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._data_path, 'w') as f:
                json.dump(default_data, f, indent=2)
            logger.info(f"Created default salary data at {self._data_path}")
        except Exception as e:
            logger.warning(f"Could not save default salary data: {e}")


class SalaryService:
    """
    High-level salary analysis service.
    """
    
    def __init__(
        self,
        provider: SalaryDataProvider | None = None,
    ) -> None:
        self._provider = provider or LocalSalaryProvider()
        if isinstance(self._provider, LocalSalaryProvider):
            self._provider.load()
    
    def evaluate_offer(
        self,
        offered_salary: float,
        query: SalaryQuery,
    ) -> SalaryInsight:
        """
        Evaluate a salary offer against market data.
        
        Args:
            offered_salary: The offered salary (yearly)
            query: Query parameters for comparison
        
        Returns:
            SalaryInsight with analysis
        """
        salary_range = self._provider.get_salary_range(query)
        
        if salary_range is None:
            # Return default range if no data
            salary_range = SalaryRange(
                min=50000, max=150000, median=80000,
                p25=60000, p50=80000, p75=100000, p90=130000,
            )
        
        # Determine position
        position, percentile = self._calculate_position(
            offered_salary, salary_range
        )
        
        # Get skill premiums
        skill_premiums = self._provider.get_skills_premium(
            query.skills, query.role
        )
        top_skills = sorted(
            skill_premiums.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        # Generate comparison text
        comparison = self._generate_comparison_text(
            offered_salary, salary_range, position
        )
        
        return SalaryInsight(
            query=query,
            range=salary_range,
            your_position=position,
            position_percentile=percentile,
            comparison_text=comparison,
            top_paying_skills=top_skills,
            trend=SalaryTrend.STABLE,  # Would need historical data
            trend_percent=3.5,  # Placeholder
            data_freshness=datetime.utcnow(),
            sample_size=500,  # Placeholder
            confidence=0.7,
        )
    
    def suggest_target(self, query: SalaryQuery) -> SalaryRange:
        """Suggest target salary range for negotiation."""
        base_range = self._provider.get_salary_range(query)
        
        if base_range is None:
            return SalaryRange(
                min=70000, max=120000, median=90000,
                p25=75000, p50=90000, p75=105000, p90=115000,
            )
        
        # Suggest asking for P50-P75 range
        return SalaryRange(
            min=base_range.p50,
            max=base_range.p90,
            median=base_range.p75,
            p25=base_range.p50,
            p50=base_range.p75,
            p75=base_range.p90,
            p90=base_range.p90 * 1.1,
            currency=base_range.currency,
            period=base_range.period,
        )
    
    def _calculate_position(
        self,
        salary: float,
        range: SalaryRange,
    ) -> tuple[MarketPosition, float]:
        """Calculate market position and percentile."""
        if salary < range.p25:
            percentile = (salary / range.p25) * 25
            position = MarketPosition.WELL_BELOW
        elif salary < range.p50:
            percentile = 25 + ((salary - range.p25) / (range.p50 - range.p25)) * 25
            position = MarketPosition.BELOW
        elif salary < range.p75:
            percentile = 50 + ((salary - range.p50) / (range.p75 - range.p50)) * 25
            position = MarketPosition.AT_MARKET
        elif salary < range.p90:
            percentile = 75 + ((salary - range.p75) / (range.p90 - range.p75)) * 15
            position = MarketPosition.ABOVE
        else:
            percentile = 90 + min(10, ((salary - range.p90) / range.p90) * 20)
            position = MarketPosition.WELL_ABOVE
        
        return position, percentile
    
    def _generate_comparison_text(
        self,
        salary: float,
        range: SalaryRange,
        position: MarketPosition,
    ) -> str:
        """Generate human-readable comparison."""
        diff_from_median = salary - range.p50
        diff_percent = (diff_from_median / range.p50) * 100
        
        position_text = {
            MarketPosition.WELL_BELOW: "significantly below market",
            MarketPosition.BELOW: "below market average",
            MarketPosition.AT_MARKET: "at market rate",
            MarketPosition.ABOVE: "above market average",
            MarketPosition.WELL_ABOVE: "significantly above market",
        }[position]
        
        return (
            f"${salary:,.0f} is {position_text}. "
            f"Market median is ${range.p50:,.0f} ({diff_percent:+.1f}% difference)."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Singleton
# ─────────────────────────────────────────────────────────────────────────────

_service: SalaryService | None = None


def get_salary_service() -> SalaryService:
    global _service
    if _service is None:
        _service = SalaryService()
    return _service
```

---

## ✅ چک‌لیست تکمیل فاز

### کد - Outcome Tracking
- [ ] `src/aria/core/outcomes/schema.py` — ApplicationOutcome Schema
- [ ] `src/aria/core/outcomes/tracker.py` — OutcomeTracker
- [ ] `src/aria/core/outcomes/analyzer.py` — OutcomeAnalyzer
- [ ] `src/aria/core/outcomes/email_parser.py` — Email Parser
- [ ] `src/aria/core/outcomes/reports.py` — Report Generator
- [ ] `src/aria/api/routes/outcomes.py` — API Endpoints
- [ ] `src/aria/cli/commands/outcome.py` — CLI Commands

### 🆕 کد - BI & ROI Tracking
- [ ] `src/aria/core/outcomes/analytics.py` — BI Analytics Engine
- [ ] `src/aria/api/routes/analytics.py` — BI API Endpoints
- [ ] `config/analytics.yaml` — Analytics Configuration
- [ ] Funnel metrics calculation works
- [ ] ROI metrics calculation works
- [ ] Trend detection works
- [ ] Insight generation works
- [ ] Platform ROI breakdown works

### 🆕 کد - Outcome Taxonomy & Value Narratives
- [ ] `src/aria/core/outcomes/taxonomy.py` — Outcome Taxonomy (Action→Output→Outcome→Impact)
- [ ] `src/aria/core/outcomes/narratives.py` — Value Narratives Generator
- [ ] Taxonomy tracking works (all 4 layers)
- [ ] Attribution chain works
- [ ] Narrative generation works (session/daily/weekly/monthly)
- [ ] Value summary calculation works

### 🆕 کد - Success Prediction
- [ ] `src/aria/core/outcomes/prediction.py` — Success Prediction Model
- [ ] PredictionFeatures extraction works
- [ ] SuccessPredictionModel training works
- [ ] ML-based prediction works (when enough data)
- [ ] Rule-based fallback works (insufficient data)
- [ ] Feature importance extraction works
- [ ] Model save/load works

### 🆕 کد - Market Salary Data
- [ ] `src/aria/core/outcomes/salary.py` — Salary Insights
- [ ] LocalSalaryProvider works
- [ ] SalaryRange calculation works
- [ ] Market position evaluation works
- [ ] Skill premium calculation works
- [ ] Negotiation tips generation works
- [ ] `data/salary_data.json` bundled

### تست
- [ ] `tests/unit/outcomes/test_schema.py`
- [ ] `tests/unit/outcomes/test_tracker.py`
- [ ] `tests/unit/outcomes/test_analyzer.py`
- [ ] `tests/unit/outcomes/test_reports.py`
- [ ] `tests/unit/outcomes/test_analytics.py` — 🆕 BI tests
- [ ] `tests/integration/test_outcomes_api.py`
- [ ] `tests/integration/test_analytics_api.py` — 🆕 BI API tests

### Config
- [ ] `config/outcome_tracking.yaml`
- [ ] `config/analytics.yaml` — 🆕 Analytics config

### Data
- [ ] `data/outcomes/` directory created

---

## 📤 خروجی‌های فاز

پس از تکمیل این فاز:

1. **Outcome Tracking کامل** — از apply تا offer
2. **11 وضعیت** — Applied → Interview → Offer → Accepted
3. **Email Integration** — تشخیص خودکار از ایمیل
4. **Analytics** — Funnel metrics و score analysis
5. **Reports** — Weekly/Monthly گزارش‌ها
6. **Calibration** — پیشنهاد threshold جدید
7. **🆕 BI Analytics** — Funnel analysis, ROI calculation, trends
8. **🆕 Actionable Insights** — Data-driven recommendations
9. **🆕 Platform ROI** — Performance by job platform

---

## 🔗 لینک فاز بعدی

[فاز ۲۷: User Context Management →](phase-27-user-context.md)
