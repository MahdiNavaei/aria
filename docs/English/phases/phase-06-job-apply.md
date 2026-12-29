---
title: "Phase 6: Job Apply Plugin"
version: v1
date: "2026-02-02"
status: pending
---

# Phase 6: Job Apply Plugin

## 🎯 Phase Goal

Implement first domain plugin for job application automation:
- **Job Search** on LinkedIn and job sites
- **Job Extraction** with Crawl4AI
- **Job Matching** with user profile
- **Auto Apply** with intelligent form filling
- **AIHawk Integration** for LinkedIn

## 📋 Prerequisites and Setup

### Pre-start Checklist

```bash
# ✅ Phases 0-5 must be completed
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.eye import Eye; print('Eye OK')"
python -c "from aria.core.hand import get_hand; print('Hand OK')"
python -c "from aria.adapters.browser import BrowserAdapter; print('Browser OK')"
```

### Cloning AIHawk

```bash
cd vendor

# Clone AIHawk (29k stars) - LinkedIn job apply
git clone https://github.com/feder-cr/Jobs_Applier_AI_Agent_AIHawk.git aihawk
cd aihawk
rm -rf .git
cd ..

cd ..

# Verify
ls vendor/aihawk/
```

### Create aria_extensions structure for AIHawk

```bash
mkdir -p vendor/aihawk/aria_extensions
touch vendor/aihawk/aria_extensions/__init__.py
touch vendor/aihawk/aria_extensions/event_hooks.py
touch vendor/aihawk/aria_extensions/hitl_bridge.py
touch vendor/aihawk/aria_extensions/profile_adapter.py
touch vendor/aihawk/UPSTREAM_VERSION.md
```

### Python packages required for this phase

```bash
# Web Crawling
pip install crawl4ai>=0.4.0

# Test install
python -c "from crawl4ai import AsyncWebCrawler; print('Crawl4AI OK')"
```

### Create data folders

```bash
# Folders for profiles and jobs
mkdir -p data/profiles
mkdir -p data/jobs
mkdir -p data/applications
```

### Create sample profile

```bash
# Create sample profile file
cat > data/profiles/example.json << 'EOF'
{
    "full_name": "John Smith",
    "email": "ali@example.com",
    "phone": "+98-912-345-6789",
    "location": "Tehran, Iran",
    "headline": "Senior Software Engineer",
    "summary": "5+ years experience in Python, JavaScript, and cloud technologies.",
    "experience_level": "senior",
    "skills": ["Python", "JavaScript", "TypeScript", "React", "FastAPI", "Docker", "AWS"],
    "primary_skills": ["Python", "FastAPI", "React"],
    "total_years_experience": 5,
    "linkedin_url": "https://linkedin.com/in/alimohammadi",
    "github_url": "https://github.com/alimohammadi",
    "preferences": {
        "titles": ["Software Engineer", "Backend Developer", "Full Stack Developer"],
        "locations": ["Tehran", "Remote"],
        "remote_ok": true,
        "hybrid_ok": true,
        "on_site_ok": false,
        "min_salary": 50000,
        "job_types": ["full_time"],
        "excluded_companies": []
    }
}
EOF
```

### LinkedIn Cookies (for testing)

```bash
# To use LinkedIn, you need to log in
# ARIA will ask you to log in via HITL

# Or you can export cookies:
# 1. Log in to LinkedIn in Chrome
# 2. Use an extension like "EditThisCookie"
# 3. Export and save in config (optional)
```

### Environment Variables

```bash
# Add to .env
LINKEDIN_EMAIL=your-email@example.com  # optional
PROFILES_DIR=data/profiles
JOBS_DIR=data/jobs
APPLICATIONS_DIR=data/applications
```

### Required config files

```yaml
# config/job_apply.yaml
job_apply:
  # Sources
  sources:
    - linkedin
    - indeed
    - company_sites
  
  # Matching
  matching:
    min_score: 70
    auto_apply_threshold: 85
  
  # LinkedIn specific
  linkedin:
    easy_apply_only: false
    max_applications_per_day: 50
  
  # Form filling
  form_filling:
    use_skyvern: true
    fallback_to_manual: true
  
  # Paths
  profiles_dir: data/profiles
  jobs_dir: data/jobs
```

### Files that must exist from previous phases

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # from Phase 3
│   │   ├── eye/            # from Phase 4
│   │   ├── hand/           # from Phase 5
│   │   ├── memory/         # from Phase 2
│   │   └── llm/            # from Phase 3
│   ├── adapters/
│   │   ├── browser/        # from Phase 5
│   │   ├── desktop/        # from Phase 5
│   │   └── ml/             # from Phase 5
│   └── plugins/
│       └── job_apply/
│           └── __init__.py # ← we fill this
├── vendor/
│   ├── browser-use/        # from Phase 5
│   ├── skyvern/            # from Phase 5
│   └── aihawk/             # ← we clone this
│       ├── UPSTREAM_VERSION.md
│       └── aria_extensions/
├── config/
│   └── job_apply.yaml      # ← we create this
├── data/
│   ├── profiles/
│   │   └── example.json    # ← we create this
│   ├── jobs/
│   └── applications/
└── .env
```

### Quick Crawl4AI test

```python
# Test web crawling
python -c "
import asyncio
from crawl4ai import AsyncWebCrawler

async def test():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url='https://example.com')
        print(f'Success: {result.success}')
        print(f'Content length: {len(result.markdown)}')

asyncio.run(test())
"
```

### Quick profile loading test

```python
# Test profile
python -c "
import json
from pathlib import Path

profile_path = Path('data/profiles/example.json')
if profile_path.exists():
    profile = json.loads(profile_path.read_text())
    print(f'Profile: {profile[\"full_name\"]}')
    print(f'Skills: {profile[\"skills\"][:5]}')
else:
    print('Create example profile first!')
"
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|---------|------|---------|
| **AIHawk** | 📦 Clone to `vendor/` | LinkedIn job apply (29k stars) |
| **Crawl4AI** | 📥 pip install | JD extraction (59k stars) |
| **ApplyWizard** | 💡 Idea | Apply flow patterns |
| **genai-job-agents** | 💡 Idea | Job matching logic |

---

## Step 1: Clone AIHawk

### Description
Clone AIHawk to vendor and customize for ARIA.

### Tasks
1. Clone repository
2. Setup aria_extensions
3. Integrate with Hand

### Codex Prompt

```
Setup AIHawk in vendor for ARIA:

Reference: Docs/references-and-tools.md section 3.8.1

Execute:
```bash
cd vendor
git clone https://github.com/feder-cr/Jobs_Applier_AI_Agent_AIHawk.git aihawk
cd aihawk
rm -rf .git
cd ../..
```

Create vendor/aihawk/UPSTREAM_VERSION.md:
```markdown
# AIHawk Upstream

- **Repository**: https://github.com/feder-cr/Jobs_Applier_AI_Agent_AIHawk
- **Version**: latest
- **Date**: 2026-02-02

## Why Vendored

AIHawk provides excellent LinkedIn automation, but needs:
1. Integration with ARIA's event system (Kafka)
2. HITL hooks for CAPTCHA/2FA
3. Integration with our Brain for planning
4. Custom form filling via Skyvern

## ARIA Customizations

- aria_extensions/event_hooks.py - Kafka event emission
- aria_extensions/hitl_bridge.py - HITL integration
- aria_extensions/profile_adapter.py - Use ARIA user profile
```

Create vendor/aihawk/aria_extensions/__init__.py:
```python
"""ARIA extensions for AIHawk integration."""

from .event_hooks import AIHawkEventHooks
from .hitl_bridge import AIHawkHITL
from .profile_adapter import ProfileAdapter

__all__ = ["AIHawkEventHooks", "AIHawkHITL", "ProfileAdapter"]
```

Create vendor/aihawk/aria_extensions/event_hooks.py:
```python
"""Kafka event emission for AIHawk actions."""

from aria.utils.events import EventEmitter, EventType

class AIHawkEventHooks:
    """Hooks to emit events from AIHawk actions."""
    
    @staticmethod
    async def on_job_found(job_data: dict):
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "action": "job_found",
                "job_id": job_data.get("id"),
                "title": job_data.get("title"),
                "company": job_data.get("company")
            }
        )
    
    @staticmethod
    async def on_application_started(job_id: str):
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {"action": "apply", "job_id": job_id}
        )
    
    @staticmethod
    async def on_application_completed(job_id: str, success: bool):
        event_type = EventType.HAND_EXECUTION_COMPLETED if success else EventType.HAND_EXECUTION_FAILED
        await EventEmitter.emit(
            event_type,
            {"action": "apply", "job_id": job_id, "success": success}
        )
```
```

---

## Step 2: User Profile Model

### Description
Define user profile model for job matching.

### Tasks
1. UserProfile model
2. Profile storage
3. Profile loading

### Codex Prompt

```
Create User Profile model for Job Apply plugin in src/aria/plugins/job_apply/models/profile.py:

Reference: Docs/user-context.md

```python
from pydantic import BaseModel, Field
from typing import Any, Optional
from datetime import date
from enum import Enum
from pathlib import Path
import json

class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    EXECUTIVE = "executive"

class JobType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    REMOTE = "remote"
    HYBRID = "hybrid"
    ON_SITE = "on_site"

class Education(BaseModel):
    """Educational background."""
    degree: str
    field: str
    institution: str
    graduation_year: int | None = None
    gpa: float | None = None

class Experience(BaseModel):
    """Work experience entry."""
    title: str
    company: str
    start_date: date
    end_date: date | None = None  # None = current
    description: str = ""
    skills_used: list[str] = []
    achievements: list[str] = []
    
    @property
    def is_current(self) -> bool:
        return self.end_date is None
    
    @property
    def duration_months(self) -> int:
        end = self.end_date or date.today()
        return (end.year - self.start_date.year) * 12 + (end.month - self.start_date.month)

class JobPreferences(BaseModel):
    """Job search preferences."""
    titles: list[str] = []  # Desired job titles
    locations: list[str] = []  # Preferred locations
    remote_ok: bool = True
    hybrid_ok: bool = True
    on_site_ok: bool = False
    min_salary: int | None = None
    max_salary: int | None = None
    job_types: list[JobType] = [JobType.FULL_TIME]
    industries: list[str] = []
    company_sizes: list[str] = []  # startup, small, medium, large, enterprise
    excluded_companies: list[str] = []
    keywords: list[str] = []
    exclude_keywords: list[str] = []

class UserProfile(BaseModel):
    """Complete user profile for job applications."""
    
    # Basic info
    full_name: str
    email: str
    phone: str | None = None
    location: str | None = None
    
    # Professional summary
    headline: str = ""  # e.g., "Senior Software Engineer"
    summary: str = ""  # Professional summary
    experience_level: ExperienceLevel = ExperienceLevel.MID
    
    # Skills
    skills: list[str] = []
    primary_skills: list[str] = []  # Top skills to highlight
    
    # Experience
    experiences: list[Experience] = []
    total_years_experience: float = 0
    
    # Education
    education: list[Education] = []
    
    # Links
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None
    
    # Documents
    resume_path: Path | None = None
    cover_letter_template: str | None = None
    
    # Preferences
    preferences: JobPreferences = Field(default_factory=JobPreferences)
    
    # Metadata
    last_updated: date = Field(default_factory=date.today)
    
    @property
    def experience_summary(self) -> str:
        """Generate experience summary."""
        if not self.experiences:
            return self.summary
        
        recent = sorted(self.experiences, key=lambda x: x.start_date, reverse=True)[:3]
        parts = []
        for exp in recent:
            parts.append(f"{exp.title} at {exp.company} ({exp.duration_months // 12}+ years)")
        return "; ".join(parts)
    
    def to_dict_for_llm(self) -> dict:
        """Convert to dict optimized for LLM context."""
        return {
            "name": self.full_name,
            "headline": self.headline,
            "summary": self.summary,
            "skills": self.primary_skills or self.skills[:10],
            "experience_years": self.total_years_experience,
            "experience_level": self.experience_level.value,
            "recent_experience": self.experience_summary,
            "education": [f"{e.degree} in {e.field}" for e in self.education],
            "preferences": {
                "titles": self.preferences.titles,
                "locations": self.preferences.locations,
                "remote_ok": self.preferences.remote_ok,
                "salary_range": f"{self.preferences.min_salary}-{self.preferences.max_salary}"
                    if self.preferences.min_salary else None
            }
        }
    
    @classmethod
    def load(cls, path: Path) -> "UserProfile":
        """Load profile from JSON file."""
        data = json.loads(path.read_text())
        return cls(**data)
    
    def save(self, path: Path) -> None:
        """Save profile to JSON file."""
        path.write_text(self.model_dump_json(indent=2))

class ProfileManager:
    """Manage user profiles."""
    
    def __init__(self, profiles_dir: Path):
        self.profiles_dir = profiles_dir
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self._current_profile: UserProfile | None = None
    
    def get_profile(self, user_id: str = "default") -> UserProfile | None:
        """Get profile by user ID."""
        path = self.profiles_dir / f"{user_id}.json"
        if path.exists():
            return UserProfile.load(path)
        return None
    
    def save_profile(self, profile: UserProfile, user_id: str = "default") -> None:
        """Save profile."""
        path = self.profiles_dir / f"{user_id}.json"
        profile.save(path)
    
    def set_current(self, profile: UserProfile) -> None:
        """Set current active profile."""
        self._current_profile = profile
    
    @property
    def current(self) -> UserProfile | None:
        return self._current_profile
```

Also create example profile in data/profiles/example.json
```

---

## Step 3: Job Model

### Description
Define Job model for storing job information.

### Tasks
1. Job model
2. JobStatus enum
3. Application tracking

### Codex Prompt

```
Create Job model for Job Apply plugin in src/aria/plugins/job_apply/models/job.py:

```python
from pydantic import BaseModel, Field
from typing import Any, Optional
from datetime import datetime
from enum import Enum

class JobStatus(str, Enum):
    """Status of job in pipeline."""
    DISCOVERED = "discovered"
    EXTRACTED = "extracted"
    MATCHING = "matching"
    MATCHED = "matched"
    REJECTED = "rejected"  # Didn't match criteria
    QUEUED = "queued"
    APPLYING = "applying"
    APPLIED = "applied"
    FAILED = "failed"
    SKIPPED = "skipped"  # User skipped

class JobSource(str, Enum):
    LINKEDIN = "linkedin"
    INDEED = "indeed"
    GLASSDOOR = "glassdoor"
    COMPANY_SITE = "company_site"
    OTHER = "other"

class SalaryInfo(BaseModel):
    """Salary information."""
    min_amount: int | None = None
    max_amount: int | None = None
    currency: str = "USD"
    period: str = "yearly"  # yearly, monthly, hourly
    
    def __str__(self) -> str:
        if self.min_amount and self.max_amount:
            return f"{self.currency} {self.min_amount:,}-{self.max_amount:,}/{self.period}"
        elif self.min_amount:
            return f"{self.currency} {self.min_amount:,}+/{self.period}"
        return "Not specified"

class Job(BaseModel):
    """Job posting information."""
    
    # Identifiers
    job_id: str = Field(default_factory=lambda: str(uuid4()))
    external_id: str | None = None  # ID from source platform
    url: str
    
    # Basic info
    title: str
    company: str
    location: str | None = None
    
    # Details
    description: str = ""
    requirements: list[str] = []
    responsibilities: list[str] = []
    benefits: list[str] = []
    
    # Classification
    job_type: str | None = None  # Full-time, Part-time, etc.
    experience_level: str | None = None
    industry: str | None = None
    
    # Compensation
    salary: SalaryInfo | None = None
    
    # Source
    source: JobSource = JobSource.OTHER
    posted_date: datetime | None = None
    application_deadline: datetime | None = None
    
    # Pipeline status
    status: JobStatus = JobStatus.DISCOVERED
    
    # Matching
    match_score: float | None = None
    match_reasons: list[str] = []
    rejection_reasons: list[str] = []
    
    # Application
    applied_at: datetime | None = None
    application_method: str | None = None  # easy_apply, external, email
    confirmation_received: bool = False
    
    # Metadata
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    raw_data: dict[str, Any] = {}
    
    def mark_applied(self, method: str = "auto") -> None:
        """Mark job as applied."""
        self.status = JobStatus.APPLIED
        self.applied_at = datetime.utcnow()
        self.application_method = method
        self.last_updated = datetime.utcnow()
    
    def mark_failed(self, reason: str) -> None:
        """Mark application as failed."""
        self.status = JobStatus.FAILED
        self.rejection_reasons.append(reason)
        self.last_updated = datetime.utcnow()
    
    def update_match(self, score: float, reasons: list[str]) -> None:
        """Update match score."""
        self.match_score = score
        self.match_reasons = reasons
        self.status = JobStatus.MATCHED if score >= 70 else JobStatus.REJECTED
        self.last_updated = datetime.utcnow()

class ApplicationResult(BaseModel):
    """Result of job application attempt."""
    job_id: str
    success: bool
    method: str  # easy_apply, form_fill, redirect
    confirmation_number: str | None = None
    error: str | None = None
    screenshot_ref: str | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

---

## Step 4: Job Extractor (Crawl4AI)

### Description
Use Crawl4AI to extract job information from URL.

### Tasks
1. JobExtractor class
2. Crawl4AI integration
3. LLM parsing

### Codex Prompt

```
Create Job Extractor using Crawl4AI in src/aria/plugins/job_apply/extractor.py:

Reference: Docs/references-and-tools.md section 3.8.4 (Crawl4AI)

📥 pip install: crawl4ai

```python
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
from aria.plugins.job_apply.models.job import Job, JobSource, SalaryInfo, JobStatus
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.utils.logging import get_logger
import json
from datetime import datetime
from uuid import uuid4

logger = get_logger(__name__)

class JobExtractor:
    """
    Extract job information from URLs using Crawl4AI.
    
    Uses Crawl4AI for web crawling and LLM for structured extraction.
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self._crawler = None
    
    async def _get_crawler(self) -> AsyncWebCrawler:
        """Get or create crawler instance."""
        if self._crawler is None:
            browser_config = BrowserConfig(
                headless=True,
                verbose=False
            )
            self._crawler = AsyncWebCrawler(config=browser_config)
        return self._crawler
    
    async def extract_from_url(self, url: str) -> Job | None:
        """
        Extract job information from URL.
        
        Args:
            url: Job posting URL
        
        Returns:
            Job object with extracted information
        """
        logger.info("Extracting job from URL", url=url)
        
        try:
            # Crawl the page
            crawler = await self._get_crawler()
            
            async with crawler:
                result = await crawler.arun(
                    url=url,
                    config=CrawlerRunConfig(
                        word_count_threshold=100,
                        remove_overlay_elements=True
                    )
                )
            
            if not result.success:
                logger.error("Crawl failed", url=url, error=result.error_message)
                return None
            
            # Extract with LLM
            job_data = await self._extract_with_llm(result.markdown, url)
            
            if job_data:
                return self._create_job(job_data, url, result.markdown)
            
            return None
            
        except Exception as e:
            logger.exception("Job extraction failed", url=url)
            return None
    
    async def _extract_with_llm(self, markdown: str, url: str) -> dict | None:
        """Use LLM to extract structured job data."""
        
        prompt = f"""Extract job posting information from this content.
        
URL: {url}

Content:
{markdown[:8000]}

Output JSON with these fields:
{{
    "title": "Job Title",
    "company": "Company Name",
    "location": "City, State or Remote",
    "job_type": "Full-time/Part-time/Contract",
    "experience_level": "Entry/Mid/Senior/Lead",
    "description": "Brief description",
    "requirements": ["req1", "req2"],
    "responsibilities": ["resp1", "resp2"],
    "benefits": ["benefit1"],
    "salary_min": null or number,
    "salary_max": null or number,
    "salary_currency": "USD",
    "posted_date": "YYYY-MM-DD or null",
    "application_deadline": "YYYY-MM-DD or null",
    "industry": "Technology/Finance/etc"
}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.1,
            max_tokens=1500
        )
        
        try:
            # Extract JSON from response
            json_start = response.content.find("{")
            json_end = response.content.rfind("}") + 1
            if json_start >= 0:
                return json.loads(response.content[json_start:json_end])
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM response as JSON")
        
        return None
    
    def _create_job(self, data: dict, url: str, raw_content: str) -> Job:
        """Create Job object from extracted data."""
        
        # Determine source from URL
        source = JobSource.OTHER
        if "linkedin.com" in url:
            source = JobSource.LINKEDIN
        elif "indeed.com" in url:
            source = JobSource.INDEED
        elif "glassdoor.com" in url:
            source = JobSource.GLASSDOOR
        
        # Parse salary
        salary = None
        if data.get("salary_min") or data.get("salary_max"):
            salary = SalaryInfo(
                min_amount=data.get("salary_min"),
                max_amount=data.get("salary_max"),
                currency=data.get("salary_currency", "USD")
            )
        
        # Parse dates
        posted_date = None
        if data.get("posted_date"):
            try:
                posted_date = datetime.fromisoformat(data["posted_date"])
            except:
                pass
        
        return Job(
            job_id=str(uuid4()),
            url=url,
            title=data.get("title", "Unknown"),
            company=data.get("company", "Unknown"),
            location=data.get("location"),
            description=data.get("description", ""),
            requirements=data.get("requirements", []),
            responsibilities=data.get("responsibilities", []),
            benefits=data.get("benefits", []),
            job_type=data.get("job_type"),
            experience_level=data.get("experience_level"),
            industry=data.get("industry"),
            salary=salary,
            source=source,
            posted_date=posted_date,
            status=JobStatus.EXTRACTED,
            raw_data={"url": url, "markdown_preview": raw_content[:1000]}
        )
    
    async def extract_from_search_results(
        self,
        search_url: str,
        max_jobs: int = 10
    ) -> list[Job]:
        """Extract multiple jobs from search results page."""
        # This would parse search results and extract individual job URLs
        # Then call extract_from_url for each
        # Implementation depends on the specific job site
        pass
```

---

## Step 5: Job Matcher

### Description
Service for matching jobs with user profile.

### Tasks
1. JobMatcher class
2. Scoring algorithm
3. Preference filtering

### Codex Prompt

```
Create Job Matcher in src/aria/plugins/job_apply/matcher.py:

Reference: Docs/capability-catalog.md ML capabilities and genai-job-agents pattern

💡 Idea from genai-job-agents: Job-to-profile matching logic

```python
from aria.plugins.job_apply.models.job import Job, JobStatus
from aria.plugins.job_apply.models.profile import UserProfile, ExperienceLevel
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.utils.logging import get_logger
import json

logger = get_logger(__name__)

class JobMatcher:
    """
    Match jobs to user profile.
    
    Uses combination of:
    1. Hard filters (location, salary, etc.)
    2. Skill matching
    3. LLM-based semantic matching
    """
    
    def __init__(self, profile: UserProfile):
        self.profile = profile
        self.llm = get_llm_client()
    
    async def match(self, job: Job) -> tuple[float, list[str], list[str]]:
        """
        Match job to profile.
        
        Returns:
            (score, match_reasons, rejection_reasons)
            score: 0-100
        """
        rejection_reasons = []
        match_reasons = []
        
        # 1. Hard filters
        passed, reasons = self._apply_hard_filters(job)
        if not passed:
            return 0, [], reasons
        
        # 2. Skill matching
        skill_score, skill_reasons = self._match_skills(job)
        match_reasons.extend(skill_reasons)
        
        # 3. Experience level matching
        exp_score = self._match_experience_level(job)
        
        # 4. LLM semantic matching
        llm_score, llm_reasons = await self._llm_match(job)
        match_reasons.extend(llm_reasons)
        
        # Combine scores
        final_score = (
            skill_score * 0.35 +
            exp_score * 0.25 +
            llm_score * 0.40
        )
        
        return final_score, match_reasons, rejection_reasons
    
    def _apply_hard_filters(self, job: Job) -> tuple[bool, list[str]]:
        """Apply hard filters from preferences."""
        reasons = []
        prefs = self.profile.preferences
        
        # Excluded companies
        if job.company.lower() in [c.lower() for c in prefs.excluded_companies]:
            reasons.append(f"Company '{job.company}' is in exclusion list")
            return False, reasons
        
        # Salary check
        if job.salary and prefs.min_salary:
            if job.salary.max_amount and job.salary.max_amount < prefs.min_salary:
                reasons.append(f"Salary below minimum ({job.salary} vs {prefs.min_salary}+)")
                return False, reasons
        
        # Location/remote check
        if job.location:
            location_lower = job.location.lower()
            is_remote = "remote" in location_lower
            is_hybrid = "hybrid" in location_lower
            
            if is_remote and not prefs.remote_ok:
                reasons.append("Remote position but remote not preferred")
                return False, reasons
            
            if not is_remote and not is_hybrid and not prefs.on_site_ok:
                reasons.append("On-site position but on-site not preferred")
                return False, reasons
        
        # Exclude keywords
        job_text = f"{job.title} {job.description}".lower()
        for keyword in prefs.exclude_keywords:
            if keyword.lower() in job_text:
                reasons.append(f"Contains excluded keyword: {keyword}")
                return False, reasons
        
        return True, []
    
    def _match_skills(self, job: Job) -> tuple[float, list[str]]:
        """Match skills between job and profile."""
        user_skills = set(s.lower() for s in self.profile.skills)
        job_skills = set()
        
        # Extract skills from requirements and description
        for req in job.requirements:
            job_skills.update(word.lower() for word in req.split() if len(word) > 2)
        
        # Find matches
        matched = user_skills & job_skills
        
        if not job_skills:
            return 70, ["No specific skills mentioned in job"]
        
        match_ratio = len(matched) / len(job_skills)
        score = min(100, match_ratio * 100 + 20)  # Base 20 points
        
        reasons = []
        if matched:
            reasons.append(f"Matching skills: {', '.join(list(matched)[:5])}")
        
        return score, reasons
    
    def _match_experience_level(self, job: Job) -> float:
        """Match experience level."""
        if not job.experience_level:
            return 70  # Neutral if not specified
        
        job_level = job.experience_level.lower()
        user_level = self.profile.experience_level
        
        level_map = {
            "entry": 1, "junior": 2, "mid": 3,
            "senior": 4, "lead": 5, "executive": 6
        }
        
        user_num = level_map.get(user_level.value, 3)
        
        # Try to match job level
        job_num = 3  # Default mid
        for level, num in level_map.items():
            if level in job_level:
                job_num = num
                break
        
        # Perfect match or one level difference is good
        diff = abs(user_num - job_num)
        if diff == 0:
            return 100
        elif diff == 1:
            return 80
        elif diff == 2:
            return 50
        else:
            return 20
    
    async def _llm_match(self, job: Job) -> tuple[float, list[str]]:
        """Use LLM for semantic matching."""
        
        prompt = f"""Rate how well this job matches this candidate profile.

JOB:
Title: {job.title}
Company: {job.company}
Description: {job.description[:1000]}
Requirements: {job.requirements[:5]}

CANDIDATE:
Headline: {self.profile.headline}
Skills: {self.profile.primary_skills or self.profile.skills[:10]}
Experience: {self.profile.experience_summary}
Looking for: {self.profile.preferences.titles}

Output JSON:
{{
    "score": 0-100,
    "reasons": ["reason1", "reason2"],
    "concerns": ["concern1"]
}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.3,
            max_tokens=500
        )
        
        try:
            result = json.loads(response.content)
            return result.get("score", 50), result.get("reasons", [])
        except:
            return 50, []
    
    async def filter_and_rank(self, jobs: list[Job]) -> list[Job]:
        """Filter and rank multiple jobs."""
        results = []
        
        for job in jobs:
            score, match_reasons, rejection_reasons = await self.match(job)
            job.update_match(score, match_reasons)
            
            if job.status == JobStatus.MATCHED:
                results.append(job)
        
        # Sort by score
        results.sort(key=lambda j: j.match_score or 0, reverse=True)
        
        return results
```

---

## Step 6: Job Apply Service

### Description
Main service for running apply workflow.

### Tasks
1. JobApplyService class
2. Apply workflow
3. Integration with Hand

### Codex Prompt

```
Create Job Apply Service in src/aria/plugins/job_apply/service.py:

Reference: Docs/architecture.md and ApplyWizard flow pattern

```python
from typing import Optional
from aria.plugins.job_apply.models.job import Job, JobStatus, ApplicationResult
from aria.plugins.job_apply.models.profile import UserProfile, ProfileManager
from aria.plugins.job_apply.extractor import JobExtractor
from aria.plugins.job_apply.matcher import JobMatcher
from aria.core.hand import get_hand
from aria.core.hand.capability import Capability
from aria.adapters.browser.form_filler import FormFiller
from aria.core.memory import MemoryManager
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
from datetime import datetime

logger = get_logger(__name__)

class JobApplyService:
    """
    Main service for job application automation.
    
    Workflow:
    1. Extract job info from URL
    2. Match with user profile
    3. If matched, navigate and fill application
    4. Handle HITL for CAPTCHA/login
    5. Submit and track result
    """
    
    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self.extractor = JobExtractor()
        self._profile: UserProfile | None = None
        self._matcher: JobMatcher | None = None
        self._hand = None
        self._form_filler = None
        self._memory = None
    
    async def initialize(self, profile: UserProfile = None) -> None:
        """Initialize service with user profile."""
        if profile:
            self._profile = profile
        else:
            manager = ProfileManager(Path("data/profiles"))
            self._profile = manager.get_profile(self.user_id)
        
        if not self._profile:
            raise ValueError(f"No profile found for user: {self.user_id}")
        
        self._matcher = JobMatcher(self._profile)
        self._hand = await get_hand()
        self._form_filler = FormFiller(self._hand.browser_adapter)
        
        logger.info("JobApplyService initialized", user=self.user_id)
    
    async def process_job_url(
        self,
        url: str,
        auto_apply: bool = False,
        session_id: str = None
    ) -> Job | None:
        """
        Process a job URL through the full pipeline.
        
        Args:
            url: Job posting URL
            auto_apply: Whether to automatically apply if matched
            session_id: Session ID for tracking
        
        Returns:
            Job with updated status
        """
        session_id = session_id or f"job_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        self._memory = MemoryManager(session_id, self.user_id)
        
        # 1. Extract job info
        logger.info("Extracting job", url=url)
        job = await self.extractor.extract_from_url(url)
        
        if not job:
            logger.error("Failed to extract job", url=url)
            return None
        
        # Record in memory
        await self._memory.record_observation(
            {"action": "job_extracted", "job_title": job.title, "company": job.company},
            source="extractor"
        )
        
        # 2. Match with profile
        logger.info("Matching job", job_id=job.job_id, title=job.title)
        score, reasons, rejections = await self._matcher.match(job)
        job.update_match(score, reasons)
        
        await self._memory.record_observation(
            {"action": "job_matched", "score": score, "reasons": reasons},
            source="matcher"
        )
        
        if job.status == JobStatus.REJECTED:
            logger.info("Job rejected", job_id=job.job_id, reasons=rejections)
            return job
        
        logger.info(
            "Job matched",
            job_id=job.job_id,
            score=score,
            title=job.title
        )
        
        # 3. Auto apply if enabled
        if auto_apply and job.status == JobStatus.MATCHED:
            job.status = JobStatus.QUEUED
            result = await self.apply_to_job(job, session_id)
            
            if result.success:
                job.mark_applied(result.method)
            else:
                job.mark_failed(result.error or "Unknown error")
        
        # Save experience
        await self._memory.save_experience(
            goal=f"Process job: {job.title} at {job.company}",
            actions=[
                {"action": "extract", "url": url},
                {"action": "match", "score": score},
                {"action": "apply" if auto_apply else "queue", "status": job.status.value}
            ],
            outcome=job.status.value,
            domain="job_apply"
        )
        
        return job
    
    async def apply_to_job(
        self,
        job: Job,
        session_id: str
    ) -> ApplicationResult:
        """
        Apply to a specific job.
        
        Handles the actual application process.
        """
        logger.info("Starting application", job_id=job.job_id, url=job.url)
        job.status = JobStatus.APPLYING
        
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {"action": "apply", "job_id": job.job_id, "job_title": job.title}
        )
        
        try:
            # Navigate to job page
            result = await self._hand.execute(
                Capability.WEB_NAVIGATE,
                {"url": job.url},
                {"session_id": session_id, "domain": "job_apply"}
            )
            
            if not result.success:
                return ApplicationResult(
                    job_id=job.job_id,
                    success=False,
                    method="navigate",
                    error=result.error
                )
            
            # Take screenshot
            screenshot_result = await self._hand.execute(
                Capability.WEB_SCREENSHOT,
                {},
                {"session_id": session_id, "domain": "job_apply"}
            )
            
            # Check for Easy Apply (LinkedIn)
            if "linkedin.com" in job.url:
                return await self._apply_linkedin(job, session_id)
            
            # Generic form filling
            return await self._apply_generic(job, session_id)
            
        except Exception as e:
            logger.exception("Application failed", job_id=job.job_id)
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="error",
                error=str(e)
            )
    
    async def _apply_linkedin(
        self,
        job: Job,
        session_id: str
    ) -> ApplicationResult:
        """Apply via LinkedIn Easy Apply."""
        # Click Easy Apply button
        result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"text": "Easy Apply"},
            {"session_id": session_id, "domain": "job_apply"}
        )
        
        if not result.success:
            # Maybe need to click "Apply" first
            result = await self._hand.execute(
                Capability.WEB_CLICK,
                {"text": "Apply"},
                {"session_id": session_id, "domain": "job_apply"}
            )
        
        if not result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="linkedin_easy_apply",
                error="Could not find Apply button"
            )
        
        # Fill form using profile data
        form_data = {
            "First name": self._profile.full_name.split()[0],
            "Last name": self._profile.full_name.split()[-1],
            "Email": self._profile.email,
            "Phone": self._profile.phone or "",
            "LinkedIn": self._profile.linkedin_url or "",
        }
        
        fill_result = await self._form_filler.fill_form(form_data)
        
        # Upload resume if needed
        if self._profile.resume_path:
            await self._hand.execute(
                Capability.WEB_UPLOAD,
                {
                    "selector": "input[type='file']",
                    "file_path": str(self._profile.resume_path)
                },
                {"session_id": session_id, "domain": "job_apply"}
            )
        
        # Submit
        submit_result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"text": "Submit application"},
            {"session_id": session_id, "domain": "job_apply"}
        )
        
        # Take final screenshot
        final_screenshot = await self._hand.execute(
            Capability.WEB_SCREENSHOT,
            {},
            {"session_id": session_id, "domain": "job_apply"}
        )
        
        return ApplicationResult(
            job_id=job.job_id,
            success=submit_result.success,
            method="linkedin_easy_apply",
            screenshot_ref=final_screenshot.screenshot_ref if final_screenshot.success else None,
            error=submit_result.error if not submit_result.success else None
        )
    
    async def _apply_generic(
        self,
        job: Job,
        session_id: str
    ) -> ApplicationResult:
        """Apply via generic form filling."""
        # Similar to LinkedIn but more generic
        # Use FormFiller with vision fallback
        
        form_data = self._profile.to_dict_for_llm()
        fill_result = await self._form_filler.fill_form(form_data)
        
        return ApplicationResult(
            job_id=job.job_id,
            success=fill_result.success,
            method="form_fill",
            error=fill_result.error
        )
```

---

## Step 7: Plugin Registration

### Description
Register plugin in extensibility system.

### Tasks
1. Plugin class
2. Brain integration
3. Capability registration

### Codex Prompt

```
Create Job Apply Plugin registration in src/aria/plugins/job_apply/__init__.py:

Reference: Docs/extensibility-architecture.md

```python
"""
Job Apply Plugin for ARIA.

Provides job search, matching, and application automation.
"""

from aria.plugins.job_apply.models.job import Job, JobStatus, JobSource, ApplicationResult
from aria.plugins.job_apply.models.profile import UserProfile, ProfileManager
from aria.plugins.job_apply.extractor import JobExtractor
from aria.plugins.job_apply.matcher import JobMatcher
from aria.plugins.job_apply.service import JobApplyService

__all__ = [
    "Job",
    "JobStatus", 
    "JobSource",
    "ApplicationResult",
    "UserProfile",
    "ProfileManager",
    "JobExtractor",
    "JobMatcher",
    "JobApplyService",
    "JobApplyPlugin",
]

class JobApplyPlugin:
    """
    Job Apply domain plugin for ARIA.
    
    Registers capabilities and provides Brain with job apply actions.
    """
    
    name = "job_apply"
    version = "1.0.0"
    
    capabilities = [
        "job.search",
        "job.extract",
        "job.match",
        "job.apply",
        "job.generate_cover_letter",
    ]
    
    def __init__(self):
        self.service: JobApplyService | None = None
    
    async def initialize(self, user_id: str = "default") -> None:
        """Initialize plugin."""
        self.service = JobApplyService(user_id)
        await self.service.initialize()
    
    async def execute(
        self,
        capability: str,
        parameters: dict,
        context: dict
    ):
        """Execute a capability."""
        if capability == "job.extract":
            return await self.service.extractor.extract_from_url(
                parameters.get("url")
            )
        
        elif capability == "job.match":
            job = parameters.get("job")
            if job:
                score, reasons, _ = await self.service._matcher.match(job)
                return {"score": score, "reasons": reasons}
        
        elif capability == "job.apply":
            job = parameters.get("job")
            session_id = context.get("session_id", "default")
            if job:
                return await self.service.apply_to_job(job, session_id)
        
        elif capability == "job.process":
            url = parameters.get("url")
            auto_apply = parameters.get("auto_apply", False)
            session_id = context.get("session_id", "default")
            return await self.service.process_job_url(url, auto_apply, session_id)
        
        raise ValueError(f"Unknown capability: {capability}")
    
    def get_brain_tools(self) -> list[dict]:
        """Get tool definitions for Brain."""
        return [
            {
                "name": "job.process",
                "description": "Process a job URL: extract info, match with profile, optionally apply",
                "parameters": {
                    "url": {"type": "string", "description": "Job posting URL"},
                    "auto_apply": {"type": "boolean", "default": False}
                }
            },
            {
                "name": "job.extract",
                "description": "Extract job information from URL",
                "parameters": {
                    "url": {"type": "string", "description": "Job posting URL"}
                }
            },
            {
                "name": "job.apply",
                "description": "Apply to a matched job",
                "parameters": {
                    "job": {"type": "object", "description": "Job object to apply to"}
                }
            }
        ]

# Auto-register on import
def register_plugin():
    """Register plugin with ARIA."""
    return JobApplyPlugin()
```

Also create tests/integration/test_job_apply.py with end-to-end tests.
```

---

## ✅ Phase Completion Checklist 6

- [ ] vendor/aihawk/ cloned and customized
- [ ] UserProfile and Job models completed
- [ ] JobExtractor works with Crawl4AI
- [ ] JobMatcher scores correctly
- [ ] JobApplyService has full workflow
- [ ] LinkedIn Easy Apply works
- [ ] Plugin registered
- [ ] Tests pass

---

## 📎 Phase Outputs

```
vendor/aihawk/
├── UPSTREAM_VERSION.md
└── aria_extensions/
    ├── __init__.py
    ├── event_hooks.py
    └── hitl_bridge.py

src/aria/plugins/job_apply/
├── __init__.py
├── service.py
├── extractor.py
├── matcher.py
└── models/
    ├── __init__.py
    ├── job.py
    └── profile.py

data/profiles/
└── example.json
```

---

## ➡️ Next Phase

[Phase 7: Learning Loop](phase-07-learning.md)
