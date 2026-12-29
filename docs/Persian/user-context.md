---
title: "User Context & Persona — مدیریت context کاربر"
version: v1
date: "2026-02-02"
---

# User Context & Persona

این سند سیستم **مدیریت context کاربر** را تعریف می‌کند که شامل: profile، preferences، history، و personalization است.

**هدف:** سیستم باید کاربر را **بشناسد** و رفتار خود را با او **شخصی‌سازی** کند.

---

## 1) چرا User Context؟

### 1.1 بدون Context

```
User: "برو برام اپلای کن"
System: "به کدوم شغل؟ رزومه‌ات کجاست؟ اصلاً کی هستی؟"
```

### 1.2 با Context

```
User: "برو برام اپلای کن"
System: [می‌داند کاربر John Doe است، رزومه‌اش را دارد، 
        ترجیح می‌دهد به شغل‌های remote در حوزه AI اپلای کند]
        
        "۳ شغل مناسب پیدا کردم. می‌خوای ببینی یا مستقیم اپلای کنم؟"
```

---

## 2) User Context Components

```
┌─────────────────────────────────────────────────────────────────────┐
│                         User Context                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    1. Identity (هویت)                        │   │
│  │  • user_id, name, email                                      │   │
│  │  • authentication info                                       │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    2. Profile (پروفایل)                      │   │
│  │  • Resume/CV data                                            │   │
│  │  • Skills, experience, education                             │   │
│  │  • Location, work preferences                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                 3. Preferences (ترجیحات)                     │   │
│  │  • Communication style (فارسی/انگلیسی)                       │   │
│  │  • Confirmation behavior (همیشه بپرس/فقط مهم‌ها)            │   │
│  │  • Domain-specific preferences                               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   4. History (تاریخچه)                       │   │
│  │  • Past tasks and outcomes                                   │   │
│  │  • Interaction patterns                                      │   │
│  │  • Feedback given                                            │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                   5. Session (جلسهٔ فعلی)                    │   │
│  │  • Current task context                                      │   │
│  │  • Conversation history                                      │   │
│  │  • Temporary variables                                       │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3) Data Schemas

### 3.1 User Identity

```python
@dataclass
class UserIdentity:
    user_id: str                    # "user_001"
    name: str                       # "علی رضایی"
    email: str | None               # "ali@example.com"
    created_at: datetime
    last_active_at: datetime
```

### 3.2 User Profile (Professional)

```python
@dataclass
class UserProfile:
    profile_id: str
    user_id: str
    version: str                    # "v1"
    
    # Personal
    display_name: str               # "Ali Rezaei"
    headline: str                   # "Senior Software Engineer"
    summary: str                    # Bio/about
    
    # Contact
    email: str
    phone: str | None
    linkedin_url: str | None
    github_url: str | None
    portfolio_url: str | None
    
    # Location
    location: Location
    
    # Professional
    skills: list[Skill]
    experience: list[Experience]
    education: list[Education]
    certifications: list[Certification]
    languages: list[LanguageSkill]
    
    # Job Preferences
    job_preferences: JobPreferences
    
    # Files
    resume_file_path: str | None
    cover_letter_template: str | None
    
    # Metadata
    source: str                     # "resume_parse", "manual", "linkedin"
    created_at: datetime
    updated_at: datetime

@dataclass
class Location:
    city: str                       # "Tehran"
    country: str                    # "Iran"
    timezone: str                   # "Asia/Tehran"
    willing_to_relocate: bool
    acceptable_locations: list[str] # ["Remote", "Dubai", "Canada"]
    remote_preference: str          # "remote_only", "hybrid", "flexible"

@dataclass
class Skill:
    name: str                       # "Python"
    level: str                      # "expert", "advanced", "intermediate", "beginner"
    years: float                    # 5.5
    category: str                   # "programming", "framework", "soft_skill"
    endorsed_by: list[str]          # Sources that confirm this skill

@dataclass
class JobPreferences:
    target_roles: list[str]         # ["Software Engineer", "ML Engineer"]
    target_industries: list[str]    # ["AI/ML", "FinTech"]
    seniority_levels: list[str]     # ["senior", "lead"]
    company_sizes: list[str]        # ["startup", "mid", "large"]
    salary_expectation: SalaryRange | None
    exclude_keywords: list[str]     # ["on-site only", "clearance"]
    needs_sponsorship: bool
    max_commute_minutes: int | None
```

### 3.3 User Preferences (System)

```python
@dataclass
class UserPreferences:
    user_id: str
    
    # Communication
    language: str                   # "fa", "en"
    response_style: str             # "concise", "detailed", "friendly"
    use_emojis: bool
    
    # Confirmations
    confirm_before_submit: bool     # Always confirm before submit?
    confirm_before_skip: bool       # Confirm before skipping a job?
    auto_apply_threshold: int       # Auto-apply if score >= this (e.g., 90)
    review_band: tuple[int, int]    # (60, 89) — human review range
    
    # Notifications
    notify_on_completion: bool
    notify_on_error: bool
    notification_channel: str       # "console", "email", "telegram"
    
    # Domain-specific
    domain_preferences: dict[str, dict]  # Per-domain settings
    
    # Privacy
    save_history: bool              # Save task history?
    save_screenshots: bool          # Save screenshots?
    anonymize_logs: bool            # Remove PII from logs?

# Example domain-specific preferences
domain_preferences = {
    "job_apply": {
        "max_applies_per_day": 10,
        "avoid_companies": ["CompanyX"],
        "prioritize_remote": True,
    },
    "cursor": {
        "auto_commit": False,
        "run_tests_before_commit": True,
        "code_style": "black",
    },
    "desktop": {
        "allow_file_deletion": False,
        "require_confirm_for_install": True,
    }
}
```

### 3.4 Interaction History

```python
@dataclass
class InteractionRecord:
    interaction_id: str
    user_id: str
    session_id: str
    timestamp: datetime
    
    # What happened
    user_input: str                 # "برو به این شغل اپلای کن"
    system_response: str            # "اپلای شد"
    domain: str                     # "job_apply"
    task_type: str                  # "apply"
    
    # Outcome
    success: bool
    error: str | None
    
    # User feedback
    user_feedback: str | None       # "خوب بود", "اشتباه زد"
    rating: int | None              # 1-5
    
    # Context
    context_snapshot: dict          # State at time of interaction
```

---

## 4) Context Management

### 4.1 UserContextManager

```python
class UserContextManager:
    """Manages user context across sessions"""
    
    def __init__(self, storage: ContextStorage, user_id: str):
        self.storage = storage
        self.user_id = user_id
        self._identity: UserIdentity | None = None
        self._profile: UserProfile | None = None
        self._preferences: UserPreferences | None = None
        self._session: SessionContext | None = None
    
    async def load(self):
        """Load user context from storage"""
        self._identity = await self.storage.load_identity(self.user_id)
        self._profile = await self.storage.load_profile(self.user_id)
        self._preferences = await self.storage.load_preferences(self.user_id)
    
    @property
    def identity(self) -> UserIdentity:
        if not self._identity:
            raise ContextNotLoadedError()
        return self._identity
    
    @property
    def profile(self) -> UserProfile:
        if not self._profile:
            raise ContextNotLoadedError()
        return self._profile
    
    @property
    def preferences(self) -> UserPreferences:
        if not self._preferences:
            # Return defaults if not set
            return UserPreferences.defaults(self.user_id)
        return self._preferences
    
    def start_session(self) -> "SessionContext":
        """Start a new session"""
        self._session = SessionContext(
            session_id=generate_session_id(),
            user_id=self.user_id,
            started_at=datetime.utcnow()
        )
        return self._session
    
    async def get_context_for_prompt(self) -> dict:
        """Get context formatted for LLM prompts"""
        return {
            "user_name": self.identity.name,
            "user_skills": [s.name for s in self.profile.skills],
            "user_experience_years": sum(e.duration_years for e in self.profile.experience),
            "language_preference": self.preferences.language,
            "response_style": self.preferences.response_style,
            "job_preferences": self.profile.job_preferences.to_dict(),
            "session_history": self._session.recent_messages if self._session else [],
        }
```

### 4.2 Session Context

```python
@dataclass
class SessionContext:
    session_id: str
    user_id: str
    started_at: datetime
    
    # Conversation
    messages: list[Message] = field(default_factory=list)
    
    # Current task
    current_task: TaskContext | None = None
    
    # Temporary variables
    variables: dict[str, Any] = field(default_factory=dict)
    
    def add_user_message(self, content: str):
        self.messages.append(Message(role="user", content=content))
    
    def add_assistant_message(self, content: str):
        self.messages.append(Message(role="assistant", content=content))
    
    @property
    def recent_messages(self, limit: int = 10) -> list[Message]:
        return self.messages[-limit:]
    
    def set_variable(self, key: str, value: Any):
        self.variables[key] = value
    
    def get_variable(self, key: str, default: Any = None) -> Any:
        return self.variables.get(key, default)
```

---

## 5) Profile Management

### 5.1 Resume Parsing

```python
class ProfileBuilder:
    """Build user profile from various sources"""
    
    async def from_resume(self, file_path: Path) -> UserProfile:
        """Parse resume and create profile"""
        
        # 1. Extract text
        if file_path.suffix == ".pdf":
            text = await self.pdf_extractor.extract(file_path)
        elif file_path.suffix in [".doc", ".docx"]:
            text = await self.docx_extractor.extract(file_path)
        else:
            raise UnsupportedFormatError(file_path.suffix)
        
        # 2. Parse with LLM
        prompt = f"""
        Parse this resume and extract structured information.
        
        Resume text:
        {text}
        
        Extract:
        - Name
        - Contact info (email, phone, linkedin)
        - Skills (name, level estimate, years if mentioned)
        - Experience (company, title, dates, description)
        - Education (degree, field, institution, year)
        
        Output as JSON matching the UserProfile schema.
        """
        
        parsed = await self.llm.generate(prompt, response_format="json")
        
        # 3. Validate and create profile
        profile = UserProfile.from_dict(parsed)
        profile.resume_file_path = str(file_path)
        profile.source = "resume_parse"
        
        return profile
    
    async def from_linkedin(self, linkedin_url: str) -> UserProfile:
        """Import profile from LinkedIn"""
        # Scrape or use API
        ...
    
    async def merge_profiles(
        self, 
        base: UserProfile, 
        update: UserProfile
    ) -> UserProfile:
        """Merge two profiles, keeping best data"""
        ...
```

### 5.2 Profile Updates

```python
class ProfileManager:
    """Manage user profile lifecycle"""
    
    async def update_skill(
        self, 
        profile: UserProfile,
        skill_name: str,
        level: str | None = None,
        years: float | None = None
    ):
        """Update or add a skill"""
        existing = next(
            (s for s in profile.skills if s.name.lower() == skill_name.lower()),
            None
        )
        
        if existing:
            if level:
                existing.level = level
            if years:
                existing.years = years
        else:
            profile.skills.append(Skill(
                name=skill_name,
                level=level or "intermediate",
                years=years or 0
            ))
        
        await self.storage.save_profile(profile)
    
    async def update_from_feedback(
        self,
        profile: UserProfile,
        feedback: MatchFeedback
    ):
        """Update profile based on job match feedback"""
        
        # If user applied to jobs requiring skills they don't have listed
        if feedback.missing_skills_user_has:
            for skill in feedback.missing_skills_user_has:
                await self.update_skill(profile, skill)
        
        # Update preferences based on apply/skip patterns
        if feedback.user_skipped_reason == "company_size":
            profile.job_preferences.company_sizes.remove(
                feedback.job.company_size
            )
```

---

## 6) Personalization

### 6.1 Response Personalization

```python
class ResponsePersonalizer:
    """Personalize system responses based on user preferences"""
    
    def personalize(self, response: str, context: UserContextManager) -> str:
        prefs = context.preferences
        
        # Language
        if prefs.language == "fa" and self._is_english(response):
            response = await self.translate(response, target="fa")
        
        # Style
        if prefs.response_style == "concise":
            response = self._make_concise(response)
        elif prefs.response_style == "detailed":
            response = self._add_details(response)
        
        # Emojis
        if not prefs.use_emojis:
            response = self._remove_emojis(response)
        
        return response
```

### 6.2 Behavior Personalization

```python
class BehaviorPersonalizer:
    """Adapt system behavior based on user preferences"""
    
    async def should_auto_proceed(
        self, 
        action: str, 
        context: UserContextManager
    ) -> bool:
        """Determine if we should auto-proceed or ask confirmation"""
        
        prefs = context.preferences
        
        # Always confirm for dangerous actions
        if action in ["submit_application", "delete_file", "push_code"]:
            if action == "submit_application" and prefs.confirm_before_submit:
                return False
            # Check domain-specific
            domain_prefs = prefs.domain_preferences.get(self.current_domain, {})
            return not domain_prefs.get(f"confirm_{action}", True)
        
        # Auto-proceed for safe actions
        return True
    
    async def get_apply_decision(
        self, 
        match_score: float,
        context: UserContextManager
    ) -> str:
        """Decide whether to auto-apply, ask, or skip"""
        
        prefs = context.preferences
        
        if match_score >= prefs.auto_apply_threshold:
            return "auto_apply"
        elif match_score >= prefs.review_band[0]:
            return "ask_user"
        else:
            if prefs.confirm_before_skip:
                return "ask_user"
            return "auto_skip"
```

---

## 7) Learning from User

### 7.1 Preference Learning

```python
class PreferenceLearner:
    """Learn user preferences from behavior"""
    
    async def observe_action(
        self,
        context: UserContextManager,
        action: str,
        user_reaction: str  # "approved", "rejected", "modified"
    ):
        """Learn from user reaction to system action"""
        
        if user_reaction == "approved":
            # Reinforce current behavior
            pass
        
        elif user_reaction == "rejected":
            # Learn to not do this
            await self._record_negative_signal(action, context)
        
        elif user_reaction == "modified":
            # Learn the modification
            await self._record_correction(action, context)
    
    async def infer_preferences(
        self,
        context: UserContextManager,
        history: list[InteractionRecord]
    ) -> dict:
        """Infer preferences from interaction history"""
        
        # Analyze patterns
        skip_reasons = [h.context_snapshot.get("skip_reason") 
                       for h in history if h.task_type == "skip"]
        
        # If user frequently skips "on-site" jobs
        if skip_reasons.count("on_site") > 5:
            return {
                "inferred_preference": "remote_only",
                "confidence": 0.8,
                "evidence": "Skipped 5+ on-site jobs"
            }
        
        return {}
```

### 7.2 Feedback Collection

```python
class FeedbackCollector:
    """Collect and process user feedback"""
    
    async def ask_feedback(
        self,
        task_result: TaskResult,
        context: UserContextManager
    ) -> Feedback | None:
        """Ask user for feedback on task result"""
        
        # Only ask sometimes (not every time)
        if not self._should_ask_feedback(context):
            return None
        
        response = await self.ui.ask(
            "این کار چطور بود؟",
            options=["خوب بود 👍", "مشکل داشت 👎", "بعداً"]
        )
        
        if response == "بعداً":
            return None
        
        feedback = Feedback(
            task_id=task_result.task_id,
            rating="positive" if "خوب" in response else "negative",
            timestamp=datetime.utcnow()
        )
        
        if feedback.rating == "negative":
            feedback.details = await self.ui.ask("چه مشکلی بود؟")
        
        return feedback
```

---

## 8) Privacy & Security

### 8.1 PII Handling

```python
class PIIHandler:
    """Handle Personally Identifiable Information"""
    
    PII_PATTERNS = {
        "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "phone": r"\+?[\d\s\-\(\)]{10,}",
        "ssn": r"\d{3}-\d{2}-\d{4}",
    }
    
    def mask_pii(self, text: str) -> str:
        """Mask PII in text for logging"""
        for pii_type, pattern in self.PII_PATTERNS.items():
            text = re.sub(pattern, f"[{pii_type.upper()}_MASKED]", text)
        return text
    
    def encrypt_profile(self, profile: UserProfile) -> bytes:
        """Encrypt sensitive profile data"""
        sensitive_fields = ["email", "phone", "resume_file_path"]
        ...
```

### 8.2 Data Retention

```yaml
# config/privacy.yaml
data_retention:
  user_profile:
    retention: permanent
    encryption: true
  
  interaction_history:
    retention_days: 365
    anonymize_after_days: 90
  
  session_context:
    retention: session_only
  
  screenshots:
    retention_days: 7
    auto_delete: true
```

---

## 9) Storage

### 9.1 Local Storage (MVP)

```python
class LocalContextStorage:
    """Store user context in local files"""
    
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.profiles_dir = data_dir / "profiles"
        self.preferences_dir = data_dir / "preferences"
        self.history_dir = data_dir / "history"
    
    async def save_profile(self, profile: UserProfile):
        path = self.profiles_dir / f"{profile.user_id}.yaml"
        path.write_text(yaml.dump(profile.to_dict()))
    
    async def load_profile(self, user_id: str) -> UserProfile | None:
        path = self.profiles_dir / f"{user_id}.yaml"
        if not path.exists():
            return None
        data = yaml.safe_load(path.read_text())
        return UserProfile.from_dict(data)
```

### 9.2 Directory Structure

```
data/
├── profiles/
│   └── user_001.yaml           # User profile
├── preferences/
│   └── user_001.yaml           # User preferences
├── history/
│   └── user_001/
│       ├── 2026-02.jsonl       # Monthly history files
│       └── 2026-01.jsonl
├── resumes/
│   └── user_001/
│       └── resume_v1.pdf
└── sessions/
    └── sess_abc123.json        # Active session (temp)
```

---

## 10) وابستگی به سندهای دیگر

- **Unified Memory:** [unified-memory.md](unified-memory.md) — preference storage
- **Matching Spec:** [matching-spec.md](matching-spec.md) — profile for matching
- **Configuration:** [configuration.md](configuration.md) — user config

---

**خلاصه:**

> **Identity** = کی هستی. **Profile** = چه می‌توانی. **Preferences** = چه می‌خواهی. **History** = چه کردی. **Session** = الان چه می‌کنی. سیستم از همهٔ این‌ها برای **شخصی‌سازی** استفاده می‌کند.
