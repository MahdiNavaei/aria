---
title: "Phase 17: User Context Management"
version: v1
date: "2026-02-04"
status: pending
priority: medium
---

# Phase 17: User Context Management

## 🎯 Phase Goal

Implement full **user context management** including:
- **UserContextManager** for unified context management
- **ProfileBuilder** for resume parsing and LinkedIn import
- **PreferenceLearner** for learning preferences from behavior
- **FeedbackCollector** for collecting feedback
- **Session Management** for session handling
- **LocalContextStorage** for local storage

> 👤 **Importance:** Without this system, the agent does not know who the user is or what they want.

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0-16 must be completed
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.adapters.redis import get_state_store; print('Redis OK')"
```

### Create folder structure

```bash
# Create user context directories
mkdir -p src/aria/core/user_context
touch src/aria/core/user_context/__init__.py
touch src/aria/core/user_context/schema.py
touch src/aria/core/user_context/manager.py
touch src/aria/core/user_context/profile_builder.py
touch src/aria/core/user_context/preference_learner.py
touch src/aria/core/user_context/feedback_collector.py
touch src/aria/core/user_context/session.py
touch src/aria/core/user_context/storage.py

# Data directories
mkdir -p data/profiles
mkdir -p data/preferences
mkdir -p data/history
```

### Required Python packages

```bash
# Resume parsing
pip install python-docx>=1.0.0
pip install PyPDF2>=3.0.0
pip install pypdfium2>=4.0.0  # Better PDF parsing

# LinkedIn (optional)
pip install linkedin-api>=2.0.0  # Unofficial API

# NLP for skill extraction
pip install spacy>=3.7.0
python -m spacy download en_core_web_sm
```

### Environment Variables

```bash
# Add to .env
# User Context
USER_CONTEXT_STORAGE_PATH=data
DEFAULT_USER_ID=default_user

# Profile
RESUME_DEFAULT_PATH=data/resume.pdf
PROFILE_AUTO_UPDATE=true

# Privacy
CONTEXT_ANONYMIZE_LOGS=true
CONTEXT_SAVE_SCREENSHOTS=false
```

### Required config files

```yaml
# config/user_context.yaml
user_context:
  storage_path: ${USER_CONTEXT_STORAGE_PATH:data}
  default_user_id: ${DEFAULT_USER_ID:default_user}
  
  profile:
    auto_update: ${PROFILE_AUTO_UPDATE:true}
    resume_path: ${RESUME_DEFAULT_PATH:data/resume.pdf}
    skill_confidence_threshold: 0.7
    
  preferences:
    defaults:
      language: fa
      response_style: concise
      confirm_before_submit: true
      auto_apply_threshold: 90
      review_band: [60, 89]
      max_applies_per_day: 10
      
  history:
    max_interactions: 1000
    retention_days: 90
    
  session:
    timeout_minutes: 60
    max_concurrent: 3
    
  privacy:
    anonymize_logs: ${CONTEXT_ANONYMIZE_LOGS:true}
    save_screenshots: ${CONTEXT_SAVE_SCREENSHOTS:false}
    pii_mask_in_export: true
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── memory/         # from Phase 2
│   │   ├── outcomes/       # from Phase 16
│   │   └── user_context/   # ← we create this
│   └── adapters/
│       └── redis/          # from Phase 1
├── config/
│   └── user_context.yaml   # ← we create this
├── data/
│   ├── profiles/           # ← we create this
│   ├── preferences/        # ← we create this
│   └── history/            # ← we create this
└── .env
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **User Context Spec** | 📖 Docs | Docs/Persian/user-context.md |
| **python-docx** | 📥 pip install | Resume DOCX parsing |
| **PyPDF2** | 📥 pip install | Resume PDF parsing |
| **spaCy** | 📥 pip install | Skill extraction via NER |

---

## Step ۱: User Context Schemas

### Description
Define schemas for user identity, profile, preferences, and history.

### Tasks
1. UserIdentity schema
2. UserProfile schema
3. UserPreferences schema
4. InteractionHistory schema

### Codex Prompt

```
Create User Context Schemas in src/aria/core/user_context/schema.py:

Reference: Docs/Persian/user-context.md section 3

Defines all schemas for user context management.

```python
"""
User Context Schemas for ARIA.

Components:
- UserIdentity: Basic user identification
- UserProfile: Professional profile (resume data)
- UserPreferences: System behavior preferences
- InteractionRecord: History of interactions
- SessionContext: Current session state
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, EmailStr


# ============ Enums ============

class LanguageCode(str, Enum):
    """Supported languages."""
    FA = "fa"  # Persian
    EN = "en"  # English


class ResponseStyle(str, Enum):
    """Response style preferences."""
    CONCISE = "concise"
    DETAILED = "detailed"
    FRIENDLY = "friendly"


class SkillLevel(str, Enum):
    """Skill proficiency levels."""
    EXPERT = "expert"
    ADVANCED = "advanced"
    INTERMEDIATE = "intermediate"
    BEGINNER = "beginner"


class RemotePreference(str, Enum):
    """Remote work preferences."""
    REMOTE_ONLY = "remote_only"
    HYBRID = "hybrid"
    ON_SITE = "on_site"
    FLEXIBLE = "flexible"


class ProfileSource(str, Enum):
    """Source of profile data."""
    MANUAL = "manual"
    RESUME_PARSE = "resume_parse"
    LINKEDIN = "linkedin"
    MERGED = "merged"


# ============ Nested Models ============

class Location(BaseModel):
    """Geographic location."""
    city: str
    country: str
    timezone: str = "UTC"
    willing_to_relocate: bool = False
    acceptable_locations: list[str] = Field(default_factory=list)
    remote_preference: RemotePreference = RemotePreference.FLEXIBLE


class Skill(BaseModel):
    """Professional skill."""
    name: str
    level: SkillLevel = SkillLevel.INTERMEDIATE
    years: float | None = None
    category: str | None = None  # programming, framework, soft_skill, etc.
    endorsed_by: list[str] = Field(default_factory=list)
    
    def __hash__(self):
        return hash(self.name.lower())
    
    def __eq__(self, other):
        if isinstance(other, Skill):
            return self.name.lower() == other.name.lower()
        return False


class Experience(BaseModel):
    """Work experience entry."""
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
        """Calculate duration in years (approximate)."""
        from dateutil import parser
        start = parser.parse(self.start_date + "-01")
        if self.end_date:
            end = parser.parse(self.end_date + "-01")
        else:
            end = datetime.utcnow()
        return (end - start).days / 365.25


class Education(BaseModel):
    """Education entry."""
    institution: str
    degree: str
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    gpa: float | None = None
    achievements: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    """Professional certification."""
    name: str
    issuer: str
    issue_date: str | None = None
    expiry_date: str | None = None
    credential_id: str | None = None
    url: str | None = None


class LanguageSkill(BaseModel):
    """Language proficiency."""
    language: str
    proficiency: str  # native, fluent, professional, basic


class SalaryRange(BaseModel):
    """Salary expectations."""
    min_amount: float
    max_amount: float | None = None
    currency: str = "USD"
    period: str = "yearly"  # yearly, monthly, hourly


class JobPreferences(BaseModel):
    """Job search preferences."""
    target_roles: list[str] = Field(default_factory=list)
    target_industries: list[str] = Field(default_factory=list)
    seniority_levels: list[str] = Field(default_factory=list)  # junior, mid, senior, lead
    company_sizes: list[str] = Field(default_factory=list)  # startup, mid, large
    salary_expectation: SalaryRange | None = None
    exclude_keywords: list[str] = Field(default_factory=list)
    needs_sponsorship: bool = False
    max_commute_minutes: int | None = None


# ============ Main Models ============

class UserIdentity(BaseModel):
    """Basic user identification."""
    user_id: str
    name: str
    email: EmailStr | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active_at: datetime = Field(default_factory=datetime.utcnow)
    
    def touch(self) -> None:
        """Update last active timestamp."""
        self.last_active_at = datetime.utcnow()


class UserProfile(BaseModel):
    """Complete professional profile."""
    profile_id: str
    user_id: str
    version: str = "v1"
    
    # Personal
    display_name: str
    headline: str | None = None
    summary: str | None = None
    
    # Contact
    email: EmailStr | None = None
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    def get_top_skills(self, n: int = 10) -> list[Skill]:
        """Get top N skills by level and years."""
        level_order = {
            SkillLevel.EXPERT: 4,
            SkillLevel.ADVANCED: 3,
            SkillLevel.INTERMEDIATE: 2,
            SkillLevel.BEGINNER: 1,
        }
        return sorted(
            self.skills,
            key=lambda s: (level_order.get(s.level, 0), s.years or 0),
            reverse=True
        )[:n]
    
    def get_total_experience_years(self) -> float:
        """Calculate total experience in years."""
        return sum(exp.duration_years for exp in self.experience)
    
    def get_current_position(self) -> Experience | None:
        """Get current job."""
        for exp in self.experience:
            if exp.is_current:
                return exp
        return None


class UserPreferences(BaseModel):
    """System behavior preferences."""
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    @classmethod
    def defaults(cls, user_id: str) -> "UserPreferences":
        """Create preferences with defaults."""
        return cls(user_id=user_id)
    
    def get_domain_pref(self, domain: str, key: str, default: Any = None) -> Any:
        """Get domain-specific preference."""
        return self.domain_preferences.get(domain, {}).get(key, default)
    
    def set_domain_pref(self, domain: str, key: str, value: Any) -> None:
        """Set domain-specific preference."""
        if domain not in self.domain_preferences:
            self.domain_preferences[domain] = {}
        self.domain_preferences[domain][key] = value
        self.updated_at = datetime.utcnow()


class InteractionRecord(BaseModel):
    """Record of a user interaction."""
    interaction_id: str
    user_id: str
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # What happened
    user_input: str
    system_response: str
    domain: str
    task_type: str
    
    # Outcome
    success: bool
    error: str | None = None
    
    # User feedback
    user_feedback: str | None = None
    rating: int | None = Field(None, ge=1, le=5)
    
    # Context snapshot
    context_snapshot: dict[str, Any] | None = None


class SessionContext(BaseModel):
    """Current session context."""
    session_id: str
    user_id: str
    started_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Current state
    current_domain: str | None = None
    current_task_id: str | None = None
    current_goal: str | None = None
    
    # Conversation
    conversation_history: list[dict[str, str]] = Field(default_factory=list)
    
    # Temporary variables
    temp_vars: dict[str, Any] = Field(default_factory=dict)
    
    # Activity
    interactions_count: int = 0
    
    def touch(self) -> None:
        """Update last activity."""
        self.last_activity_at = datetime.utcnow()
    
    def add_message(self, role: str, content: str) -> None:
        """Add message to conversation history."""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        })
        self.touch()
    
    def get_recent_messages(self, n: int = 10) -> list[dict[str, str]]:
        """Get last N messages."""
        return self.conversation_history[-n:]
    
    def is_expired(self, timeout_minutes: int = 60) -> bool:
        """Check if session has expired."""
        from datetime import timedelta
        return datetime.utcnow() - self.last_activity_at > timedelta(minutes=timeout_minutes)
```

Also create src/aria/core/user_context/__init__.py with exports.
```

---

## Step ۲: UserContextManager

### Description
Main class for unified user context management.

### Tasks
1. Load/save context
2. Session management
3. Context for prompts
4. Preference updates

### Codex Prompt

```
Create UserContextManager in src/aria/core/user_context/manager.py:

Reference: Docs/Persian/user-context.md section 4

Manages all aspects of user context.

```python
"""
User Context Manager for ARIA.

Central manager for:
- Identity
- Profile
- Preferences
- Session
- History

Example:
    manager = UserContextManager("user_001")
    await manager.load()
    
    session = manager.start_session()
    context = manager.get_context_for_prompt()
"""

from datetime import datetime
from typing import Any
import uuid

from aria.config import get_settings
from aria.core.user_context.schema import (
    UserIdentity,
    UserProfile,
    UserPreferences,
    SessionContext,
    InteractionRecord,
)
from aria.core.user_context.storage import get_context_storage
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ContextNotLoadedError(Exception):
    """Raised when accessing context before loading."""
    pass


class UserContextManager:
    """
    Central manager for user context.
    
    Manages:
    - Identity (who the user is)
    - Profile (professional info)
    - Preferences (system behavior)
    - Session (current state)
    - History (past interactions)
    """
    
    def __init__(self, user_id: str | None = None):
        settings = get_settings()
        self.user_id = user_id or settings.user_context.default_user_id
        self.storage = get_context_storage()
        
        self._identity: UserIdentity | None = None
        self._profile: UserProfile | None = None
        self._preferences: UserPreferences | None = None
        self._session: SessionContext | None = None
        self._loaded = False
    
    @property
    def identity(self) -> UserIdentity:
        """Get user identity."""
        if not self._identity:
            raise ContextNotLoadedError("Identity not loaded. Call load() first.")
        return self._identity
    
    @property
    def profile(self) -> UserProfile | None:
        """Get user profile (may be None)."""
        return self._profile
    
    @property
    def preferences(self) -> UserPreferences:
        """Get user preferences (returns defaults if not set)."""
        if not self._preferences:
            return UserPreferences.defaults(self.user_id)
        return self._preferences
    
    @property
    def session(self) -> SessionContext | None:
        """Get current session."""
        return self._session
    
    @property
    def is_loaded(self) -> bool:
        """Check if context is loaded."""
        return self._loaded
    
    # ===== Load/Save =====
    
    async def load(self) -> None:
        """Load user context from storage."""
        # Load identity (create if not exists)
        self._identity = await self.storage.load_identity(self.user_id)
        if not self._identity:
            self._identity = UserIdentity(
                user_id=self.user_id,
                name=self.user_id  # Default name
            )
            await self.storage.save_identity(self._identity)
        
        # Load profile (optional)
        self._profile = await self.storage.load_profile(self.user_id)
        
        # Load preferences (optional)
        self._preferences = await self.storage.load_preferences(self.user_id)
        
        self._loaded = True
        logger.info("User context loaded", user_id=self.user_id)
    
    async def save(self) -> None:
        """Save current context to storage."""
        if self._identity:
            await self.storage.save_identity(self._identity)
        if self._profile:
            await self.storage.save_profile(self._profile)
        if self._preferences:
            await self.storage.save_preferences(self._preferences)
        
        logger.debug("User context saved", user_id=self.user_id)
    
    # ===== Identity =====
    
    async def update_identity(self, name: str | None = None, email: str | None = None) -> None:
        """Update user identity."""
        if name:
            self.identity.name = name
        if email:
            self.identity.email = email
        self.identity.touch()
        await self.storage.save_identity(self.identity)
    
    # ===== Profile =====
    
    async def set_profile(self, profile: UserProfile) -> None:
        """Set user profile."""
        profile.user_id = self.user_id
        profile.updated_at = datetime.utcnow()
        self._profile = profile
        await self.storage.save_profile(profile)
        logger.info("Profile set", user_id=self.user_id, source=profile.source.value)
    
    async def update_profile(self, **updates) -> None:
        """Update profile fields."""
        if not self._profile:
            raise ContextNotLoadedError("No profile to update")
        
        for key, value in updates.items():
            if hasattr(self._profile, key):
                setattr(self._profile, key, value)
        
        self._profile.updated_at = datetime.utcnow()
        await self.storage.save_profile(self._profile)
    
    # ===== Preferences =====
    
    async def update_preference(self, key: str, value: Any) -> None:
        """Update a single preference."""
        if not self._preferences:
            self._preferences = UserPreferences.defaults(self.user_id)
        
        if hasattr(self._preferences, key):
            setattr(self._preferences, key, value)
            self._preferences.updated_at = datetime.utcnow()
            await self.storage.save_preferences(self._preferences)
            logger.debug("Preference updated", key=key, value=value)
    
    async def set_domain_preference(self, domain: str, key: str, value: Any) -> None:
        """Set domain-specific preference."""
        if not self._preferences:
            self._preferences = UserPreferences.defaults(self.user_id)
        
        self._preferences.set_domain_pref(domain, key, value)
        await self.storage.save_preferences(self._preferences)
    
    def get_domain_preference(self, domain: str, key: str, default: Any = None) -> Any:
        """Get domain-specific preference."""
        return self.preferences.get_domain_pref(domain, key, default)
    
    # ===== Session =====
    
    def start_session(self, domain: str | None = None) -> SessionContext:
        """Start a new session."""
        self._session = SessionContext(
            session_id=f"sess_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
            user_id=self.user_id,
            current_domain=domain
        )
        logger.info("Session started", session_id=self._session.session_id)
        return self._session
    
    def end_session(self) -> None:
        """End current session."""
        if self._session:
            logger.info(
                "Session ended",
                session_id=self._session.session_id,
                duration_seconds=(datetime.utcnow() - self._session.started_at).total_seconds(),
                interactions=self._session.interactions_count
            )
            self._session = None
    
    def get_or_create_session(self, domain: str | None = None) -> SessionContext:
        """Get existing session or create new one."""
        settings = get_settings()
        timeout = settings.user_context.session.timeout_minutes
        
        if self._session and not self._session.is_expired(timeout):
            self._session.touch()
            return self._session
        
        return self.start_session(domain)
    
    # ===== History =====
    
    async def record_interaction(
        self,
        user_input: str,
        system_response: str,
        domain: str,
        task_type: str,
        success: bool,
        error: str | None = None
    ) -> InteractionRecord:
        """Record an interaction."""
        if not self._session:
            self._session = self.start_session(domain)
        
        record = InteractionRecord(
            interaction_id=f"int_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            session_id=self._session.session_id,
            user_input=user_input,
            system_response=system_response,
            domain=domain,
            task_type=task_type,
            success=success,
            error=error
        )
        
        await self.storage.save_interaction(record)
        self._session.interactions_count += 1
        
        return record
    
    async def get_recent_interactions(self, limit: int = 20) -> list[InteractionRecord]:
        """Get recent interactions."""
        return await self.storage.load_interactions(self.user_id, limit)
    
    # ===== Context for Prompts =====
    
    def get_context_for_prompt(self) -> dict[str, Any]:
        """
        Get context formatted for LLM prompts.
        
        Returns:
            Dict with user context for prompt injection
        """
        context = {
            "user": {
                "id": self.user_id,
                "name": self.identity.name if self._identity else self.user_id,
            },
            "preferences": {
                "language": self.preferences.language.value,
                "response_style": self.preferences.response_style.value,
                "confirm_before_submit": self.preferences.confirm_before_submit,
            }
        }
        
        # Add profile if available
        if self._profile:
            context["profile"] = {
                "headline": self._profile.headline,
                "location": self._profile.location.city if self._profile.location else None,
                "top_skills": [s.name for s in self._profile.get_top_skills(5)],
                "experience_years": round(self._profile.get_total_experience_years(), 1),
                "current_position": (
                    f"{self._profile.get_current_position().title} at {self._profile.get_current_position().company}"
                    if self._profile.get_current_position()
                    else None
                )
            }
            
            if self._profile.job_preferences:
                context["job_preferences"] = {
                    "target_roles": self._profile.job_preferences.target_roles,
                    "remote_preference": (
                        self._profile.location.remote_preference.value
                        if self._profile.location
                        else None
                    ),
                    "needs_sponsorship": self._profile.job_preferences.needs_sponsorship,
                }
        
        # Add session context
        if self._session:
            context["session"] = {
                "id": self._session.session_id,
                "domain": self._session.current_domain,
                "current_goal": self._session.current_goal,
                "recent_messages": self._session.get_recent_messages(3),
            }
        
        return context
    
    def get_resume_text(self) -> str | None:
        """Get resume as text for matching."""
        if not self._profile:
            return None
        
        parts = []
        
        # Header
        parts.append(f"# {self._profile.display_name}")
        if self._profile.headline:
            parts.append(self._profile.headline)
        
        # Summary
        if self._profile.summary:
            parts.append(f"\n## Summary\n{self._profile.summary}")
        
        # Skills
        if self._profile.skills:
            parts.append("\n## Skills")
            skill_strs = [f"- {s.name} ({s.level.value})" for s in self._profile.get_top_skills(20)]
            parts.extend(skill_strs)
        
        # Experience
        if self._profile.experience:
            parts.append("\n## Experience")
            for exp in self._profile.experience:
                period = f"{exp.start_date} - {exp.end_date or 'Present'}"
                parts.append(f"\n### {exp.title} at {exp.company}")
                parts.append(f"{period}")
                if exp.description:
                    parts.append(exp.description)
        
        # Education
        if self._profile.education:
            parts.append("\n## Education")
            for edu in self._profile.education:
                parts.append(f"- {edu.degree} in {edu.field_of_study or 'N/A'}, {edu.institution}")
        
        return "\n".join(parts)


# Singleton
_managers: dict[str, UserContextManager] = {}


def get_user_context_manager(user_id: str | None = None) -> UserContextManager:
    """Get or create user context manager."""
    settings = get_settings()
    user_id = user_id or settings.user_context.default_user_id
    
    if user_id not in _managers:
        _managers[user_id] = UserContextManager(user_id)
    
    return _managers[user_id]


async def get_loaded_context(user_id: str | None = None) -> UserContextManager:
    """Get context manager with context loaded."""
    manager = get_user_context_manager(user_id)
    if not manager.is_loaded:
        await manager.load()
    return manager
```
```

---

## Step ۳: ProfileBuilder

### Description
Build profile from multiple sources: resume, LinkedIn, manual.

### Tasks
1. Resume parsing (PDF/DOCX)
2. LinkedIn import
3. Profile merging
4. Skill extraction

### Codex Prompt

```
Create ProfileBuilder in src/aria/core/user_context/profile_builder.py:

Reference: Docs/Persian/user-context.md section 5

Builds user profiles from various sources.

```python
"""
Profile Builder for ARIA.

Builds UserProfile from:
- Resume files (PDF, DOCX)
- LinkedIn profile
- Manual input
- Merged sources

Uses NLP for skill extraction.
"""

import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from aria.core.user_context.schema import (
    UserProfile,
    ProfileSource,
    Skill,
    SkillLevel,
    Experience,
    Education,
    Location,
    RemotePreference,
    JobPreferences,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ProfileBuilder:
    """
    Builds UserProfile from various sources.
    
    Methods:
    - from_resume(path): Parse resume file
    - from_linkedin(url): Import from LinkedIn
    - from_manual(data): Create from dict
    - merge(profiles): Merge multiple profiles
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
    
    # ===== Resume Parsing =====
    
    def from_resume(self, file_path: str) -> UserProfile:
        """
        Parse resume file and create profile.
        
        Supports: PDF, DOCX
        
        Args:
            file_path: Path to resume file
        
        Returns:
            UserProfile with extracted data
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Resume not found: {file_path}")
        
        # Extract text based on file type
        if path.suffix.lower() == ".pdf":
            text = self._extract_pdf_text(path)
        elif path.suffix.lower() in {".docx", ".doc"}:
            text = self._extract_docx_text(path)
        else:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        
        # Parse sections
        sections = self._parse_sections(text)
        
        # Extract components
        name = self._extract_name(sections, text)
        contact = self._extract_contact(text)
        skills = self._extract_skills(text)
        experience = self._extract_experience(sections)
        education = self._extract_education(sections)
        
        profile = UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            display_name=name or "Unknown",
            headline=self._guess_headline(experience),
            summary=sections.get("summary") or sections.get("about"),
            email=contact.get("email"),
            phone=contact.get("phone"),
            linkedin_url=contact.get("linkedin"),
            skills=skills,
            experience=experience,
            education=education,
            resume_file_path=str(path.absolute()),
            source=ProfileSource.RESUME_PARSE
        )
        
        logger.info(
            "Profile built from resume",
            name=name,
            skills_count=len(skills),
            experience_count=len(experience)
        )
        
        return profile
    
    def _extract_pdf_text(self, path: Path) -> str:
        """Extract text from PDF."""
        try:
            import pypdfium2 as pdfium
            
            pdf = pdfium.PdfDocument(str(path))
            text_parts = []
            
            for page in pdf:
                textpage = page.get_textpage()
                text_parts.append(textpage.get_text_bounded())
            
            return "\n".join(text_parts)
            
        except ImportError:
            # Fallback to PyPDF2
            try:
                from PyPDF2 import PdfReader
                
                reader = PdfReader(str(path))
                text_parts = []
                
                for page in reader.pages:
                    text_parts.append(page.extract_text() or "")
                
                return "\n".join(text_parts)
                
            except ImportError:
                raise ImportError("Install pypdfium2 or PyPDF2 for PDF parsing")
    
    def _extract_docx_text(self, path: Path) -> str:
        """Extract text from DOCX."""
        try:
            from docx import Document
            
            doc = Document(str(path))
            paragraphs = []
            
            for para in doc.paragraphs:
                paragraphs.append(para.text)
            
            return "\n".join(paragraphs)
            
        except ImportError:
            raise ImportError("Install python-docx for DOCX parsing")
    
    def _parse_sections(self, text: str) -> dict[str, str]:
        """Parse resume into sections."""
        sections = {}
        
        # Common section headers
        section_patterns = [
            (r"(?i)summary|about|profile|objective", "summary"),
            (r"(?i)experience|work\s*history|employment", "experience"),
            (r"(?i)education|academic", "education"),
            (r"(?i)skills|technical\s*skills|competencies", "skills"),
            (r"(?i)certifications?|certificates?", "certifications"),
            (r"(?i)projects?", "projects"),
        ]
        
        lines = text.split("\n")
        current_section = "header"
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this is a section header
            found_section = False
            for pattern, section_name in section_patterns:
                if re.match(pattern, line) and len(line) < 50:
                    # Save previous section
                    if current_content:
                        sections[current_section] = "\n".join(current_content)
                    current_section = section_name
                    current_content = []
                    found_section = True
                    break
            
            if not found_section:
                current_content.append(line)
        
        # Save last section
        if current_content:
            sections[current_section] = "\n".join(current_content)
        
        return sections
    
    def _extract_name(self, sections: dict, full_text: str) -> str | None:
        """Extract name from resume."""
        # Usually first non-empty line
        header = sections.get("header", full_text.split("\n")[0])
        lines = header.strip().split("\n")
        
        for line in lines[:3]:
            line = line.strip()
            # Name is usually a line with 2-4 words, no numbers
            if line and not re.search(r"\d", line):
                words = line.split()
                if 2 <= len(words) <= 5:
                    return line
        
        return None
    
    def _extract_contact(self, text: str) -> dict[str, str | None]:
        """Extract contact information."""
        contact = {"email": None, "phone": None, "linkedin": None}
        
        # Email
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
        if email_match:
            contact["email"] = email_match.group()
        
        # Phone
        phone_match = re.search(r"[\+\d][\d\s\-\(\)]{8,15}\d", text)
        if phone_match:
            contact["phone"] = phone_match.group()
        
        # LinkedIn
        linkedin_match = re.search(r"linkedin\.com/in/[\w-]+", text, re.I)
        if linkedin_match:
            contact["linkedin"] = f"https://{linkedin_match.group()}"
        
        return contact
    
    def _extract_skills(self, text: str) -> list[Skill]:
        """Extract skills from text."""
        skills = []
        
        # Common tech skills to look for
        tech_skills = {
            # Programming
            "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
            "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
            # Web
            "react", "vue", "angular", "node.js", "django", "flask", "fastapi",
            "spring", "express", "html", "css", "sass", "tailwind",
            # Data
            "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
            "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras",
            # DevOps
            "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
            "jenkins", "gitlab", "github actions", "ci/cd",
            # Other
            "git", "linux", "agile", "scrum", "rest api", "graphql", "microservices",
        }
        
        text_lower = text.lower()
        
        for skill_name in tech_skills:
            if skill_name in text_lower:
                # Guess level based on context
                level = self._guess_skill_level(skill_name, text_lower)
                skills.append(Skill(
                    name=skill_name.title() if len(skill_name) > 3 else skill_name.upper(),
                    level=level,
                    category="technical"
                ))
        
        return skills
    
    def _guess_skill_level(self, skill: str, text: str) -> SkillLevel:
        """Guess skill level from context."""
        # Look for years of experience
        pattern = rf"(\d+)\+?\s*years?\s*(?:of\s*)?(?:experience\s*(?:with|in))?\s*{re.escape(skill)}"
        match = re.search(pattern, text, re.I)
        
        if match:
            years = int(match.group(1))
            if years >= 5:
                return SkillLevel.EXPERT
            elif years >= 3:
                return SkillLevel.ADVANCED
            elif years >= 1:
                return SkillLevel.INTERMEDIATE
            else:
                return SkillLevel.BEGINNER
        
        return SkillLevel.INTERMEDIATE  # Default
    
    def _extract_experience(self, sections: dict) -> list[Experience]:
        """Extract work experience."""
        experience = []
        
        exp_text = sections.get("experience", "")
        if not exp_text:
            return experience
        
        # Simple pattern: Look for company/title pairs followed by dates
        # This is a basic implementation - real parsing would need more sophistication
        lines = exp_text.split("\n")
        
        current_exp = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Look for date patterns
            date_match = re.search(
                r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4})\s*[-–—]\s*((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4}|present|current)",
                line, re.I
            )
            
            if date_match:
                # This line has dates, likely a new experience entry
                if current_exp:
                    experience.append(current_exp)
                
                # Extract dates
                start_date = self._normalize_date(date_match.group(1))
                end_raw = date_match.group(2)
                end_date = None if end_raw.lower() in {"present", "current"} else self._normalize_date(end_raw)
                
                # Title and company are usually before dates
                title_company = line[:date_match.start()].strip()
                parts = re.split(r"\s+(?:at|@|-|,)\s+", title_company, maxsplit=1)
                
                title = parts[0] if parts else "Unknown"
                company = parts[1] if len(parts) > 1 else "Unknown"
                
                current_exp = Experience(
                    company=company,
                    title=title,
                    start_date=start_date,
                    end_date=end_date
                )
            elif current_exp:
                # Add to description
                if current_exp.description:
                    current_exp.description += f"\n{line}"
                else:
                    current_exp.description = line
        
        if current_exp:
            experience.append(current_exp)
        
        return experience
    
    def _normalize_date(self, date_str: str) -> str:
        """Normalize date string to YYYY-MM format."""
        # Handle "Jan 2020", "January 2020", etc.
        months = {
            "jan": "01", "feb": "02", "mar": "03", "apr": "04",
            "may": "05", "jun": "06", "jul": "07", "aug": "08",
            "sep": "09", "oct": "10", "nov": "11", "dec": "12"
        }
        
        date_str = date_str.lower().strip()
        
        # Extract month and year
        for month_name, month_num in months.items():
            if month_name in date_str:
                year_match = re.search(r"\d{4}", date_str)
                if year_match:
                    return f"{year_match.group()}-{month_num}"
        
        # If just year
        year_match = re.search(r"\d{4}", date_str)
        if year_match:
            return f"{year_match.group()}-01"
        
        return date_str
    
    def _extract_education(self, sections: dict) -> list[Education]:
        """Extract education."""
        education = []
        
        edu_text = sections.get("education", "")
        if not edu_text:
            return education
        
        # Look for degree patterns
        degree_patterns = [
            r"(ph\.?d\.?|doctor)",
            r"(m\.?s\.?|master)",
            r"(b\.?s\.?|b\.?a\.?|bachelor)",
        ]
        
        lines = edu_text.split("\n")
        
        for line in lines:
            if not line.strip():
                continue
            
            degree = None
            field = None
            institution = None
            
            # Check for degree
            for pattern in degree_patterns:
                if re.search(pattern, line, re.I):
                    match = re.search(pattern, line, re.I)
                    degree = match.group(1).upper()
                    
                    # Try to find field of study
                    field_match = re.search(rf"{pattern}\s+(?:in|of)?\s+([A-Za-z\s]+)", line, re.I)
                    if field_match:
                        field = field_match.group(1).strip()
                    
                    break
            
            # Look for institution (usually after comma or newline)
            parts = re.split(r",|\n", line)
            for part in parts:
                part = part.strip()
                if part and "university" in part.lower() or "college" in part.lower() or "institute" in part.lower():
                    institution = part
                    break
            
            if degree or institution:
                education.append(Education(
                    institution=institution or "Unknown",
                    degree=degree or "Degree",
                    field_of_study=field
                ))
        
        return education
    
    def _guess_headline(self, experience: list[Experience]) -> str | None:
        """Generate headline from experience."""
        if experience:
            current = next((e for e in experience if e.is_current), None)
            if current:
                return f"{current.title} at {current.company}"
            elif experience:
                return f"Former {experience[0].title}"
        return None
    
    # ===== Manual Creation =====
    
    def from_manual(self, data: dict[str, Any]) -> UserProfile:
        """
        Create profile from manual input.
        
        Args:
            data: Dict with profile fields
        
        Returns:
            UserProfile
        """
        profile = UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            source=ProfileSource.MANUAL,
            **data
        )
        
        return profile
    
    # ===== Merging =====
    
    def merge(self, *profiles: UserProfile) -> UserProfile:
        """
        Merge multiple profiles into one.
        
        Priority: Later profiles override earlier ones for simple fields.
        Lists (skills, experience) are merged and deduplicated.
        
        Args:
            *profiles: Profiles to merge
        
        Returns:
            Merged UserProfile
        """
        if not profiles:
            raise ValueError("At least one profile required")
        
        base = profiles[0]
        merged = UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            display_name=base.display_name,
            source=ProfileSource.MERGED
        )
        
        all_skills = set()
        all_experience = []
        all_education = []
        
        for profile in profiles:
            # Simple fields: later wins
            if profile.display_name:
                merged.display_name = profile.display_name
            if profile.headline:
                merged.headline = profile.headline
            if profile.summary:
                merged.summary = profile.summary
            if profile.email:
                merged.email = profile.email
            if profile.phone:
                merged.phone = profile.phone
            if profile.linkedin_url:
                merged.linkedin_url = profile.linkedin_url
            if profile.github_url:
                merged.github_url = profile.github_url
            if profile.location:
                merged.location = profile.location
            if profile.job_preferences:
                merged.job_preferences = profile.job_preferences
            
            # Lists: merge
            all_skills.update(profile.skills)
            all_experience.extend(profile.experience)
            all_education.extend(profile.education)
        
        merged.skills = list(all_skills)
        merged.experience = all_experience  # TODO: deduplicate
        merged.education = all_education  # TODO: deduplicate
        
        return merged


def get_profile_builder(user_id: str) -> ProfileBuilder:
    """Get profile builder for user."""
    return ProfileBuilder(user_id)
```
```

---

## Step ۴: Local Context Storage

### Description
Store context in local files.

### Tasks
1. JSON file storage
2. Load/save operations
3. Migration support

### Codex Prompt

```
Create Context Storage in src/aria/core/user_context/storage.py:

```python
"""
Context Storage for ARIA.

Stores user context in local JSON files:
- data/profiles/{user_id}.json
- data/preferences/{user_id}.json
- data/history/{user_id}/

Thread-safe file operations.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any
import threading

from aria.config import get_settings
from aria.core.user_context.schema import (
    UserIdentity,
    UserProfile,
    UserPreferences,
    InteractionRecord,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ContextStorage:
    """
    Local file storage for user context.
    
    Structure:
    - {storage_path}/identities/{user_id}.json
    - {storage_path}/profiles/{user_id}.json
    - {storage_path}/preferences/{user_id}.json
    - {storage_path}/history/{user_id}/
    """
    
    def __init__(self, base_path: str | None = None):
        settings = get_settings()
        self.base_path = Path(base_path or settings.user_context.storage_path)
        
        # Create directories
        self.identities_path = self.base_path / "identities"
        self.profiles_path = self.base_path / "profiles"
        self.preferences_path = self.base_path / "preferences"
        self.history_path = self.base_path / "history"
        
        for path in [self.identities_path, self.profiles_path, self.preferences_path, self.history_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # Thread safety
        self._locks: dict[str, threading.Lock] = {}
    
    def _get_lock(self, key: str) -> threading.Lock:
        """Get lock for key."""
        if key not in self._locks:
            self._locks[key] = threading.Lock()
        return self._locks[key]
    
    def _read_json(self, path: Path) -> dict | None:
        """Read JSON file."""
        if not path.exists():
            return None
        
        with self._get_lock(str(path)):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    
    def _write_json(self, path: Path, data: dict) -> None:
        """Write JSON file."""
        with self._get_lock(str(path)):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    
    # ===== Identity =====
    
    async def load_identity(self, user_id: str) -> UserIdentity | None:
        """Load user identity."""
        path = self.identities_path / f"{user_id}.json"
        data = self._read_json(path)
        
        if data:
            return UserIdentity.model_validate(data)
        return None
    
    async def save_identity(self, identity: UserIdentity) -> None:
        """Save user identity."""
        path = self.identities_path / f"{identity.user_id}.json"
        self._write_json(path, identity.model_dump(mode="json"))
    
    # ===== Profile =====
    
    async def load_profile(self, user_id: str) -> UserProfile | None:
        """Load user profile."""
        path = self.profiles_path / f"{user_id}.json"
        data = self._read_json(path)
        
        if data:
            return UserProfile.model_validate(data)
        return None
    
    async def save_profile(self, profile: UserProfile) -> None:
        """Save user profile."""
        path = self.profiles_path / f"{profile.user_id}.json"
        self._write_json(path, profile.model_dump(mode="json"))
    
    # ===== Preferences =====
    
    async def load_preferences(self, user_id: str) -> UserPreferences | None:
        """Load user preferences."""
        path = self.preferences_path / f"{user_id}.json"
        data = self._read_json(path)
        
        if data:
            return UserPreferences.model_validate(data)
        return None
    
    async def save_preferences(self, preferences: UserPreferences) -> None:
        """Save user preferences."""
        path = self.preferences_path / f"{preferences.user_id}.json"
        self._write_json(path, preferences.model_dump(mode="json"))
    
    # ===== History =====
    
    async def save_interaction(self, record: InteractionRecord) -> None:
        """Save interaction record."""
        user_path = self.history_path / record.user_id
        user_path.mkdir(exist_ok=True)
        
        # Save as individual file
        date_prefix = record.timestamp.strftime("%Y%m%d")
        filename = f"{date_prefix}_{record.interaction_id}.json"
        
        path = user_path / filename
        self._write_json(path, record.model_dump(mode="json"))
    
    async def load_interactions(
        self,
        user_id: str,
        limit: int = 20
    ) -> list[InteractionRecord]:
        """Load recent interactions."""
        user_path = self.history_path / user_id
        
        if not user_path.exists():
            return []
        
        records = []
        files = sorted(user_path.glob("*.json"), reverse=True)[:limit]
        
        for file in files:
            data = self._read_json(file)
            if data:
                records.append(InteractionRecord.model_validate(data))
        
        return records
    
    # ===== Cleanup =====
    
    async def cleanup_old_history(self, user_id: str, retention_days: int = 90) -> int:
        """Remove interactions older than retention period."""
        user_path = self.history_path / user_id
        
        if not user_path.exists():
            return 0
        
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        deleted = 0
        
        for file in user_path.glob("*.json"):
            # Extract date from filename
            date_str = file.stem.split("_")[0]
            try:
                file_date = datetime.strptime(date_str, "%Y%m%d")
                if file_date < cutoff:
                    file.unlink()
                    deleted += 1
            except ValueError:
                continue
        
        if deleted > 0:
            logger.info(f"Cleaned up {deleted} old interactions", user_id=user_id)
        
        return deleted


# Singleton
_storage: ContextStorage | None = None


def get_context_storage() -> ContextStorage:
    """Get context storage singleton."""
    global _storage
    if _storage is None:
        _storage = ContextStorage()
    return _storage
```
```

---

## Step ۵: PreferenceLearner و FeedbackCollector

### Description
Learn preferences from user behavior and collect feedback.

### Codex Prompt

```
Create PreferenceLearner and FeedbackCollector in separate files.

1. src/aria/core/user_context/preference_learner.py:

```python
"""
Preference Learner for ARIA.

Learns user preferences from:
- Interaction patterns
- Explicit feedback
- Task outcomes
"""

from datetime import datetime, timedelta
from collections import Counter

from aria.core.user_context.manager import get_user_context_manager
from aria.core.user_context.storage import get_context_storage
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PreferenceLearner:
    """
    Learns preferences from user behavior.
    
    Learns:
    - Response style (concise vs detailed)
    - Confirmation frequency
    - Domain-specific patterns
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.storage = get_context_storage()
    
    async def analyze_and_suggest(self) -> dict:
        """
        Analyze interactions and suggest preference updates.
        
        Returns:
            Dict of suggested preference updates
        """
        suggestions = {}
        
        # Load recent interactions
        interactions = await self.storage.load_interactions(self.user_id, limit=100)
        
        if len(interactions) < 10:
            logger.debug("Not enough interactions for preference learning")
            return suggestions
        
        # Analyze response length preference
        suggestions["response_style"] = self._analyze_response_preference(interactions)
        
        # Analyze domain patterns
        suggestions["domain_preferences"] = self._analyze_domain_patterns(interactions)
        
        # Analyze success patterns
        suggestions["auto_apply_threshold"] = self._analyze_score_threshold(interactions)
        
        return suggestions
    
    def _analyze_response_preference(self, interactions) -> str | None:
        """Analyze preferred response style."""
        # Look for follow-up questions asking for more/less detail
        detail_requests = 0
        concise_requests = 0
        
        for interaction in interactions:
            input_lower = interaction.user_input.lower()
            
            if any(phrase in input_lower for phrase in ["more detail", "explain more", "tell me more"]):
                detail_requests += 1
            elif any(phrase in input_lower for phrase in ["shorter", "brief", "just the", "tldr"]):
                concise_requests += 1
        
        if detail_requests > concise_requests + 3:
            return "detailed"
        elif concise_requests > detail_requests + 3:
            return "concise"
        
        return None
    
    def _analyze_domain_patterns(self, interactions) -> dict:
        """Analyze domain-specific patterns."""
        domain_stats = {}
        
        for interaction in interactions:
            domain = interaction.domain
            
            if domain not in domain_stats:
                domain_stats[domain] = {
                    "total": 0,
                    "success": 0,
                    "task_types": Counter()
                }
            
            domain_stats[domain]["total"] += 1
            if interaction.success:
                domain_stats[domain]["success"] += 1
            domain_stats[domain]["task_types"][interaction.task_type] += 1
        
        return domain_stats
    
    def _analyze_score_threshold(self, interactions) -> int | None:
        """Suggest auto-apply threshold based on outcomes."""
        # This would integrate with outcome tracking
        # For now, return None (no suggestion)
        return None
    
    async def apply_suggestions(self, suggestions: dict) -> list[str]:
        """
        Apply suggested preferences.
        
        Returns:
            List of applied suggestions
        """
        applied = []
        manager = get_user_context_manager(self.user_id)
        
        if not manager.is_loaded:
            await manager.load()
        
        if suggestions.get("response_style"):
            await manager.update_preference("response_style", suggestions["response_style"])
            applied.append(f"response_style = {suggestions['response_style']}")
        
        if suggestions.get("auto_apply_threshold"):
            await manager.update_preference(
                "auto_apply_threshold",
                suggestions["auto_apply_threshold"]
            )
            applied.append(f"auto_apply_threshold = {suggestions['auto_apply_threshold']}")
        
        return applied


async def learn_preferences(user_id: str) -> dict:
    """Learn and optionally apply preferences."""
    learner = PreferenceLearner(user_id)
    return await learner.analyze_and_suggest()
```

2. src/aria/core/user_context/feedback_collector.py:

```python
"""
Feedback Collector for ARIA.

Collects and processes user feedback:
- Explicit ratings (1-5)
- Text feedback
- Implicit signals (corrections, retries)
"""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from aria.core.user_context.storage import get_context_storage
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FeedbackEntry(BaseModel):
    """User feedback entry."""
    feedback_id: str = Field(default_factory=lambda: f"fb_{uuid.uuid4().hex[:12]}")
    user_id: str
    session_id: str | None = None
    interaction_id: str | None = None
    
    # Feedback content
    rating: int | None = Field(None, ge=1, le=5)
    text: str | None = None
    category: str | None = None  # bug, improvement, praise, etc.
    
    # Context
    domain: str | None = None
    task_type: str | None = None
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FeedbackCollector:
    """
    Collects and manages user feedback.
    
    Features:
    - Explicit feedback collection
    - Implicit signal detection
    - Feedback analysis
    """
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.storage = get_context_storage()
    
    async def collect(
        self,
        rating: int | None = None,
        text: str | None = None,
        category: str | None = None,
        session_id: str | None = None,
        interaction_id: str | None = None,
        domain: str | None = None,
        task_type: str | None = None
    ) -> FeedbackEntry:
        """
        Collect feedback from user.
        
        Args:
            rating: 1-5 rating
            text: Text feedback
            category: Feedback category
            session_id: Related session
            interaction_id: Related interaction
            domain: Task domain
            task_type: Task type
        
        Returns:
            Created FeedbackEntry
        """
        entry = FeedbackEntry(
            user_id=self.user_id,
            session_id=session_id,
            interaction_id=interaction_id,
            rating=rating,
            text=text,
            category=category,
            domain=domain,
            task_type=task_type
        )
        
        await self._save_feedback(entry)
        
        logger.info(
            "Feedback collected",
            feedback_id=entry.feedback_id,
            rating=rating,
            category=category
        )
        
        return entry
    
    async def _save_feedback(self, entry: FeedbackEntry) -> None:
        """Save feedback to storage."""
        # Store in history directory
        import json
        from pathlib import Path
        
        feedback_path = self.storage.history_path / self.user_id / "feedback"
        feedback_path.mkdir(parents=True, exist_ok=True)
        
        filename = f"{entry.timestamp.strftime('%Y%m%d')}_{entry.feedback_id}.json"
        filepath = feedback_path / filename
        
        with open(filepath, "w") as f:
            json.dump(entry.model_dump(mode="json"), f, indent=2, default=str)
    
    async def get_recent_feedback(self, limit: int = 10) -> list[FeedbackEntry]:
        """Get recent feedback entries."""
        from pathlib import Path
        import json
        
        feedback_path = self.storage.history_path / self.user_id / "feedback"
        
        if not feedback_path.exists():
            return []
        
        entries = []
        files = sorted(feedback_path.glob("*.json"), reverse=True)[:limit]
        
        for file in files:
            with open(file) as f:
                data = json.load(f)
                entries.append(FeedbackEntry.model_validate(data))
        
        return entries
    
    async def get_average_rating(self, domain: str | None = None) -> float | None:
        """Get average rating."""
        entries = await self.get_recent_feedback(limit=50)
        
        if domain:
            entries = [e for e in entries if e.domain == domain]
        
        ratings = [e.rating for e in entries if e.rating is not None]
        
        if ratings:
            return sum(ratings) / len(ratings)
        return None
    
    def detect_implicit_feedback(
        self,
        user_input: str,
        previous_response: str | None = None
    ) -> dict[str, Any]:
        """
        Detect implicit feedback from user behavior.
        
        Args:
            user_input: Current user input
            previous_response: Previous system response
        
        Returns:
            Dict with detected signals
        """
        signals = {
            "is_correction": False,
            "is_retry": False,
            "sentiment": "neutral"
        }
        
        input_lower = user_input.lower()
        
        # Detect corrections
        correction_phrases = ["no", "not", "wrong", "incorrect", "that's not", "i meant"]
        for phrase in correction_phrases:
            if phrase in input_lower:
                signals["is_correction"] = True
                break
        
        # Detect retries
        retry_phrases = ["try again", "retry", "once more", "repeat"]
        for phrase in retry_phrases:
            if phrase in input_lower:
                signals["is_retry"] = True
                break
        
        # Simple sentiment (could use NLP for better detection)
        positive_words = ["thanks", "great", "good", "perfect", "awesome", "nice"]
        negative_words = ["bad", "terrible", "awful", "wrong", "broken", "useless"]
        
        pos_count = sum(1 for w in positive_words if w in input_lower)
        neg_count = sum(1 for w in negative_words if w in input_lower)
        
        if pos_count > neg_count:
            signals["sentiment"] = "positive"
        elif neg_count > pos_count:
            signals["sentiment"] = "negative"
        
        return signals


def get_feedback_collector(user_id: str) -> FeedbackCollector:
    """Get feedback collector for user."""
    return FeedbackCollector(user_id)
```
```

---

## ✅ Phase Completion Checklist

### کد
- [ ] `src/aria/core/user_context/schema.py` — All schemas
- [ ] `src/aria/core/user_context/manager.py` — UserContextManager
- [ ] `src/aria/core/user_context/profile_builder.py` — ProfileBuilder
- [ ] `src/aria/core/user_context/storage.py` — ContextStorage
- [ ] `src/aria/core/user_context/preference_learner.py` — PreferenceLearner
- [ ] `src/aria/core/user_context/feedback_collector.py` — FeedbackCollector
- [ ] `src/aria/core/user_context/session.py` — Session utilities (optional)

### تست
- [ ] `tests/unit/user_context/test_schema.py`
- [ ] `tests/unit/user_context/test_manager.py`
- [ ] `tests/unit/user_context/test_profile_builder.py`
- [ ] `tests/unit/user_context/test_storage.py`

### Config
- [ ] `config/user_context.yaml`

### Data
- [ ] `data/profiles/`
- [ ] `data/preferences/`
- [ ] `data/history/`

---

## 📤 Phase outputs

After completing this phase:

1. **Full User Context** — Identity, Profile, Preferences
2. **Resume Parsing** — PDF/DOCX to profile
3. **Preference Learning** — learns from behavior
4. **Feedback Collection** — rating and text feedback
5. **Session Management** — session tracking
6. **Context for LLM** — ready for prompt injection

---

## 🔗 Next phase

[Phase 18: Matching Enhancement →](phase-18-matching.md)
