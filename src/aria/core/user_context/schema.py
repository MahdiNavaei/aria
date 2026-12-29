"""
User Context Schemas for ARIA.

Components:
- UserIdentity: Basic user identification
- UserProfile: Professional profile (resume data)
- UserPreferences: System behavior preferences
- InteractionRecord: History of interactions
- SessionContext: Current session state
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _normalize_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


# ============ Enums ============

class LanguageCode(str, Enum):
    FA = "fa"
    EN = "en"


class ResponseStyle(str, Enum):
    CONCISE = "concise"
    DETAILED = "detailed"
    FRIENDLY = "friendly"


class SkillLevel(str, Enum):
    EXPERT = "expert"
    ADVANCED = "advanced"
    INTERMEDIATE = "intermediate"
    BEGINNER = "beginner"


class RemotePreference(str, Enum):
    REMOTE_ONLY = "remote_only"
    HYBRID = "hybrid"
    ON_SITE = "on_site"
    FLEXIBLE = "flexible"


class ProfileSource(str, Enum):
    MANUAL = "manual"
    RESUME_PARSE = "resume_parse"
    LINKEDIN = "linkedin"
    MERGED = "merged"


# ============ Nested Models ============

class Location(BaseModel):
    city: str
    country: str
    timezone: str = "UTC"
    willing_to_relocate: bool = False
    acceptable_locations: list[str] = Field(default_factory=list)
    remote_preference: RemotePreference = RemotePreference.FLEXIBLE


class Skill(BaseModel):
    name: str
    level: SkillLevel = SkillLevel.INTERMEDIATE
    years: float | None = None
    category: str | None = None

    def __hash__(self) -> int:
        return hash(self.name.lower())

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Skill):
            return self.name.lower() == other.name.lower()
        return False


class Experience(BaseModel):
    company: str
    title: str
    location: str | None = None
    start_date: str  # YYYY-MM or YYYY
    end_date: str | None = None  # None = current
    description: str | None = None
    highlights: list[str] = Field(default_factory=list)
    skills_used: list[str] = Field(default_factory=list)

    @property
    def is_current(self) -> bool:
        return self.end_date is None

    @property
    def duration_years(self) -> float:
        try:
            from dateutil import parser as dp
            start = dp.parse(self.start_date + "-01" if len(self.start_date) <= 7 else self.start_date)
            if self.end_date:
                end = dp.parse(self.end_date + "-01" if len(self.end_date) <= 7 else self.end_date)
            else:
                end = _utcnow_naive()
            return max(0, (end - start).days / 365.25)
        except Exception:
            return 0.0


class Education(BaseModel):
    institution: str
    degree: str
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    gpa: float | None = None
    achievements: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    name: str
    issuer: str
    issue_date: str | None = None
    expiry_date: str | None = None
    credential_id: str | None = None
    url: str | None = None


class LanguageSkill(BaseModel):
    language: str
    proficiency: str  # native, fluent, professional, basic


class SalaryExpectation(BaseModel):
    min_amount: float
    max_amount: float | None = None
    currency: str = "USD"
    period: str = "yearly"


class JobPreferences(BaseModel):
    target_roles: list[str] = Field(default_factory=list)
    target_industries: list[str] = Field(default_factory=list)
    seniority_levels: list[str] = Field(default_factory=list)
    company_sizes: list[str] = Field(default_factory=list)
    salary_expectation: SalaryExpectation | None = None
    exclude_keywords: list[str] = Field(default_factory=list)
    needs_sponsorship: bool | None = None
    max_commute_minutes: int | None = None


# ============ Main Models ============

class UserIdentity(BaseModel):
    user_id: str
    name: str
    email: str | None = None
    created_at: datetime = Field(default_factory=_utcnow_naive)
    last_active_at: datetime = Field(default_factory=_utcnow_naive)

    def touch(self) -> None:
        self.last_active_at = _utcnow_naive()


class UserProfile(BaseModel):
    profile_id: str
    user_id: str
    version: str = "v1"

    # Personal
    display_name: str
    headline: str | None = None
    summary: str | None = None

    # Contact
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None

    # Location
    location: Location | None = None

    # Professional
    skills: list[Skill] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    languages: list[LanguageSkill] = Field(default_factory=list)

    # Job Preferences
    job_preferences: JobPreferences | None = None

    # Files
    resume_file_path: str | None = None
    cover_letter_template: str | None = None

    # Metadata
    source: ProfileSource = ProfileSource.MANUAL
    created_at: datetime = Field(default_factory=_utcnow_naive)
    updated_at: datetime = Field(default_factory=_utcnow_naive)

    def get_top_skills(self, n: int = 10) -> list[Skill]:
        level_order = {SkillLevel.EXPERT: 4, SkillLevel.ADVANCED: 3, SkillLevel.INTERMEDIATE: 2, SkillLevel.BEGINNER: 1}
        return sorted(self.skills, key=lambda s: (level_order.get(s.level, 0), s.years or 0), reverse=True)[:n]

    def get_total_experience_years(self) -> float:
        return sum(exp.duration_years for exp in self.experience)

    def get_current_position(self) -> Experience | None:
        for exp in self.experience:
            if exp.is_current:
                return exp
        return None


class UserPreferences(BaseModel):
    user_id: str

    # Communication
    language: LanguageCode = LanguageCode.FA
    response_style: ResponseStyle = ResponseStyle.CONCISE
    use_emojis: bool = False

    # Confirmations
    confirm_before_submit: bool = True
    confirm_before_skip: bool = False
    auto_apply_threshold: int = 90
    review_band_min: int = 60
    review_band_max: int = 89

    # Notifications
    notify_on_completion: bool = True
    notify_on_error: bool = True
    notification_channel: str = "console"

    # Domain-specific
    domain_preferences: dict[str, dict[str, Any]] = Field(default_factory=dict)

    # Privacy
    save_history: bool = True
    save_screenshots: bool = False
    anonymize_logs: bool = True

    # Metadata
    created_at: datetime = Field(default_factory=_utcnow_naive)
    updated_at: datetime = Field(default_factory=_utcnow_naive)

    @classmethod
    def defaults(cls, user_id: str) -> UserPreferences:
        return cls(user_id=user_id)

    def get_domain_pref(self, domain: str, key: str, default: Any = None) -> Any:
        return self.domain_preferences.get(domain, {}).get(key, default)

    def set_domain_pref(self, domain: str, key: str, value: Any) -> None:
        if domain not in self.domain_preferences:
            self.domain_preferences[domain] = {}
        self.domain_preferences[domain][key] = value
        self.updated_at = _utcnow_naive()


class InteractionRecord(BaseModel):
    interaction_id: str
    user_id: str
    session_id: str
    timestamp: datetime = Field(default_factory=_utcnow_naive)

    user_input: str
    system_response: str
    domain: str
    task_type: str

    success: bool
    error: str | None = None

    user_feedback: str | None = None
    rating: int | None = Field(None, ge=1, le=5)

    context_snapshot: dict[str, Any] | None = None


class SessionContext(BaseModel):
    session_id: str
    user_id: str
    started_at: datetime = Field(default_factory=_utcnow_naive)
    last_activity_at: datetime = Field(default_factory=_utcnow_naive)

    current_domain: str | None = None
    current_task_id: str | None = None
    current_goal: str | None = None

    conversation_history: list[dict[str, str]] = Field(default_factory=list)
    temp_vars: dict[str, Any] = Field(default_factory=dict)
    interactions_count: int = 0

    def touch(self) -> None:
        self.last_activity_at = _utcnow_naive()

    def add_message(self, role: str, content: str) -> None:
        self.conversation_history.append({"role": role, "content": content, "timestamp": _utcnow_naive().isoformat()})
        self.touch()

    def get_recent_messages(self, n: int = 10) -> list[dict[str, str]]:
        return self.conversation_history[-n:]

    def is_expired(self, timeout_minutes: int = 60) -> bool:
        return _utcnow_naive() - _normalize_naive_utc(self.last_activity_at) > timedelta(minutes=timeout_minutes)
