---
title: "Phase 28: Matching Enhancement — سیستم 3 لایه‌ای Matching"
version: v2
date: "2026-02-05"
status: final
priority: high
depends_on: ["phase-27"]
enables: ["phase-29"]
---

# فاز ۲۸: Matching Enhancement (بهبود سیستم Matching)

## 🎯 هدف فاز

پیاده‌سازی کامل **سیستم 3 لایه‌ای matching** بین Job Description و Resume:
- **Layer 1: Hard Filters** — فیلترهای سخت (pass/fail)
- **Layer 2: Overlap Scoring** — امتیازدهی کمی (0-100)
- **Layer 3: LLM Justification** — تحلیل کیفی با LLM
- **MatchEvidence Schema** — شواهد کامل برای هر تصمیم
- **Calibration System** — تنظیم thresholds بر اساس outcomes
- **Cover Letter Generation** — تولید cover letter شخصی‌سازی شده

> 🎯 **اهمیت:** Matching دقیق = نرخ interview بالاتر = صرفه‌جویی در وقت

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۱۷ تکمیل شده باشند
python -c "from aria.core.user_context import get_user_context_manager; print('Context OK')"
python -c "from aria.core.outcomes import get_outcome_tracker; print('Outcomes OK')"
python -c "from aria.core.llm import get_client; print('LLM OK')"
```

### ایجاد ساختار فولدرها

```bash
mkdir -p src/aria/core/matching
touch src/aria/core/matching/__init__.py
touch src/aria/core/matching/schema.py
touch src/aria/core/matching/hard_filters.py
touch src/aria/core/matching/overlap_scoring.py
touch src/aria/core/matching/llm_justification.py
touch src/aria/core/matching/matcher.py
touch src/aria/core/matching/calibration.py
touch src/aria/core/matching/cover_letter.py
touch src/aria/core/matching/job_ranker.py
```

### پکیج‌های Python مورد نیاز

```bash
# Semantic similarity
pip install sentence-transformers>=2.2.0

# NLP
pip install spacy>=3.7.0
```

### فایل‌های config مورد نیاز

```yaml
# config/matching.yaml
matching:
  # Thresholds
  min_score_to_apply: 75
  min_score_to_auto_apply: 90
  review_band_min: 60
  review_band_max: 89
  
  # Weights
  weights:
    skills: 0.40
    experience: 0.25
    education: 0.15
    domain: 0.20
  
  # Hard filters
  hard_filters:
    check_location: true
    check_visa: true
    check_seniority: true
    check_must_have_skills: true
    check_exclude_keywords: true
    
  # LLM justification
  llm:
    enabled: true
    confidence_adjustment_max: 10
    red_flag_penalty: 15
    
  # Calibration
  calibration:
    enabled: true
    min_samples: 50
    update_interval_days: 7
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **Matching Spec** | 📖 Docs | Docs/Persian/matching-spec.md |
| **sentence-transformers** | 📥 pip | Semantic skill matching |
| **AIHawk** | 💡 Idea | Resume matching patterns |

---

## گام ۱: Matching Schemas

### پرامپت Codex

```
Create Matching Schemas in src/aria/core/matching/schema.py:

Reference: Docs/Persian/matching-spec.md

```python
"""
Matching Schemas for ARIA.

Defines:
- JDExtraction: Extracted job description data
- MatchEvidence: Complete match evidence
- MatchResult: Final match result with decision
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MatchDecision(str, Enum):
    """Match decision."""
    APPLY = "apply"           # Score >= threshold
    AUTO_APPLY = "auto_apply" # Score >= auto_apply threshold
    SKIP = "skip"             # Score < threshold or hard filter failed
    REVIEW = "review"         # In review band, needs human decision


class MatchLabel(str, Enum):
    """Match quality label."""
    STRONG = "strong"         # 90-100
    GOOD = "good"             # 80-89
    MODERATE = "moderate"     # 70-79
    WEAK = "weak"             # 60-69
    POOR = "poor"             # <60


class HardFilterResult(BaseModel):
    """Result of a hard filter check."""
    filter_name: str
    passed: bool
    reason: str | None = None
    details: dict[str, Any] | None = None


class HardFiltersResult(BaseModel):
    """Combined hard filters result."""
    all_passed: bool
    results: list[HardFilterResult]
    failed_filters: list[str] = Field(default_factory=list)
    
    def get_failure_reasons(self) -> list[str]:
        """Get reasons for failures."""
        return [r.reason for r in self.results if not r.passed and r.reason]


class SkillsEvidence(BaseModel):
    """Evidence for skills matching."""
    score: float
    exact_matches: list[str]
    semantic_matches: dict[str, str]  # job_skill -> matched_candidate_skill
    missing_skills: list[str]
    extra_skills: list[str]
    total_required: int
    total_matched: int


class ExperienceEvidence(BaseModel):
    """Evidence for experience matching."""
    score: float
    required_range: str  # "3-5 years"
    candidate_years: float
    fit: str  # good_fit, under_qualified, over_qualified
    relevant_roles: list[str] = Field(default_factory=list)


class EducationEvidence(BaseModel):
    """Evidence for education matching."""
    score: float
    required_level: str
    candidate_level: str
    field_match: bool
    institution_prestige: str | None = None


class DomainEvidence(BaseModel):
    """Evidence for domain/industry matching."""
    score: float
    match_type: str  # exact, related, transferable, no_match
    job_domain: str
    candidate_domains: list[str]
    matched_domain: str | None = None
    related_domains: list[str] = Field(default_factory=list)


class LLMJustification(BaseModel):
    """LLM analysis result."""
    reasoning: str
    confidence_adjustment: int  # -10 to +10
    red_flags: list[str]
    green_flags: list[str]
    culture_fit_notes: str | None = None
    questions: list[str] = Field(default_factory=list)


class OverlapScores(BaseModel):
    """All overlap scores."""
    skills: SkillsEvidence
    experience: ExperienceEvidence
    education: EducationEvidence
    domain: DomainEvidence
    
    # Weighted final
    weighted_score: float
    
    # Individual scores
    skills_score: float = Field(ge=0, le=100)
    experience_score: float = Field(ge=0, le=100)
    education_score: float = Field(ge=0, le=100)
    domain_score: float = Field(ge=0, le=100)


class JDExtraction(BaseModel):
    """Extracted job description data."""
    job_id: str | None = None
    url: str | None = None
    
    # Basic info
    title: str
    company: str
    location: str | None = None
    remote: bool = False
    
    # Requirements
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    experience_min_years: int | None = None
    experience_max_years: int | None = None
    education_level: str | None = None
    education_field: str | None = None
    
    # Work details
    seniority: str | None = None  # junior, mid, senior, lead
    job_type: str | None = None  # full-time, part-time, contract
    industry: str | None = None
    
    # Requirements
    requires_sponsorship: bool | None = None
    security_clearance: bool = False
    
    # Salary (if mentioned)
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    
    # Raw
    description_text: str | None = None
    
    # Metadata
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class MatchEvidence(BaseModel):
    """Complete match evidence."""
    evidence_id: str
    
    # Inputs
    job_ref: str
    profile_ref: str
    
    # JD data
    jd: JDExtraction
    
    # Results
    hard_filters: HardFiltersResult
    overlap_scores: OverlapScores | None = None  # None if hard filters failed
    llm_justification: LLMJustification | None = None
    
    # Final
    final_score: float
    label: MatchLabel
    decision: MatchDecision
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: int | None = None


class MatchResult(BaseModel):
    """Simplified match result for API."""
    score: float
    label: MatchLabel
    decision: MatchDecision
    evidence_ref: str
    
    # Quick access
    hard_filters_passed: bool
    top_matches: list[str]  # Top matching skills
    missing_critical: list[str]  # Critical missing skills
    red_flags: list[str]
    
    # Recommendation
    recommendation: str  # "Strong match - apply immediately"


def get_label_for_score(score: float) -> MatchLabel:
    """Get label for score."""
    if score >= 90:
        return MatchLabel.STRONG
    elif score >= 80:
        return MatchLabel.GOOD
    elif score >= 70:
        return MatchLabel.MODERATE
    elif score >= 60:
        return MatchLabel.WEAK
    else:
        return MatchLabel.POOR


def get_decision_for_score(
    score: float,
    hard_filters_passed: bool,
    min_score: int = 75,
    auto_apply_score: int = 90,
    review_min: int = 60,
    review_max: int = 89
) -> MatchDecision:
    """Get decision based on score and filters."""
    if not hard_filters_passed:
        return MatchDecision.SKIP
    
    if score >= auto_apply_score:
        return MatchDecision.AUTO_APPLY
    elif score >= min_score:
        return MatchDecision.APPLY
    elif review_min <= score < min_score:
        return MatchDecision.REVIEW
    else:
        return MatchDecision.SKIP
```
```

---

## گام ۲: Hard Filters

### پرامپت Codex

```
Create Hard Filters in src/aria/core/matching/hard_filters.py:

Reference: Docs/Persian/matching-spec.md section 2.2

```python
"""
Hard Filters for ARIA Matching.

Layer 1: Pass/fail checks that must all pass before scoring.

Filters:
- Location eligibility
- Visa/work authorization
- Seniority level
- Must-have skills
- Exclude keywords
"""

from aria.core.matching.schema import (
    HardFilterResult,
    HardFiltersResult,
    JDExtraction,
)
from aria.core.user_context.schema import UserProfile, JobPreferences, Location
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HardFilterChecker:
    """
    Checks hard filters for job-profile match.
    
    All filters must pass for overlap scoring to proceed.
    """
    
    def __init__(self, profile: UserProfile):
        self.profile = profile
        self.location = profile.location
        self.job_prefs = profile.job_preferences
    
    def check_all(self, jd: JDExtraction) -> HardFiltersResult:
        """
        Run all hard filter checks.
        
        Args:
            jd: Extracted job description
        
        Returns:
            HardFiltersResult with all results
        """
        results = []
        
        # Run each filter
        results.append(self.check_location(jd))
        results.append(self.check_visa(jd))
        results.append(self.check_seniority(jd))
        results.append(self.check_must_have_skills(jd))
        results.append(self.check_exclude_keywords(jd))
        
        # Compile result
        failed = [r.filter_name for r in results if not r.passed]
        all_passed = len(failed) == 0
        
        return HardFiltersResult(
            all_passed=all_passed,
            results=results,
            failed_filters=failed
        )
    
    def check_location(self, jd: JDExtraction) -> HardFilterResult:
        """Check location eligibility."""
        # If job is remote, always pass
        if jd.remote:
            return HardFilterResult(
                filter_name="location",
                passed=True,
                reason="Job is remote"
            )
        
        if not self.location:
            return HardFilterResult(
                filter_name="location",
                passed=True,
                reason="No location preference set"
            )
        
        # Check if job location is acceptable
        acceptable = self.location.acceptable_locations
        
        if not acceptable:
            # No restrictions
            return HardFilterResult(
                filter_name="location",
                passed=True,
                reason="No location restrictions"
            )
        
        # Check match
        job_location = (jd.location or "").lower()
        
        for loc in acceptable:
            if loc.lower() in job_location or job_location in loc.lower():
                return HardFilterResult(
                    filter_name="location",
                    passed=True,
                    reason=f"Location matches: {loc}"
                )
        
        # Check remote preference
        if self.location.remote_preference.value == "remote_only" and not jd.remote:
            return HardFilterResult(
                filter_name="location",
                passed=False,
                reason=f"Requires remote but job is in {jd.location}"
            )
        
        # Check willing to relocate
        if self.location.willing_to_relocate:
            return HardFilterResult(
                filter_name="location",
                passed=True,
                reason="Willing to relocate"
            )
        
        return HardFilterResult(
            filter_name="location",
            passed=False,
            reason=f"Job location ({jd.location}) not in acceptable locations"
        )
    
    def check_visa(self, jd: JDExtraction) -> HardFilterResult:
        """Check visa/work authorization."""
        if not self.job_prefs:
            return HardFilterResult(
                filter_name="visa",
                passed=True,
                reason="No visa preference set"
            )
        
        # If job requires work auth and candidate needs sponsorship
        if jd.requires_sponsorship is False and self.job_prefs.needs_sponsorship:
            return HardFilterResult(
                filter_name="visa",
                passed=False,
                reason="Job does not provide sponsorship but candidate requires it"
            )
        
        return HardFilterResult(
            filter_name="visa",
            passed=True,
            reason="Visa requirement compatible"
        )
    
    def check_seniority(self, jd: JDExtraction) -> HardFilterResult:
        """Check seniority level match."""
        if not jd.seniority:
            return HardFilterResult(
                filter_name="seniority",
                passed=True,
                reason="No seniority specified in job"
            )
        
        if not self.job_prefs or not self.job_prefs.seniority_levels:
            return HardFilterResult(
                filter_name="seniority",
                passed=True,
                reason="No seniority preference set"
            )
        
        job_level = jd.seniority.lower()
        acceptable = [s.lower() for s in self.job_prefs.seniority_levels]
        
        if job_level in acceptable:
            return HardFilterResult(
                filter_name="seniority",
                passed=True,
                reason=f"Seniority matches: {job_level}"
            )
        
        return HardFilterResult(
            filter_name="seniority",
            passed=False,
            reason=f"Job seniority ({jd.seniority}) not in preferred levels"
        )
    
    def check_must_have_skills(self, jd: JDExtraction) -> HardFilterResult:
        """Check must-have skills are present."""
        if not jd.required_skills:
            return HardFilterResult(
                filter_name="must_have_skills",
                passed=True,
                reason="No required skills specified"
            )
        
        candidate_skills = {s.name.lower() for s in self.profile.skills}
        required = {s.lower() for s in jd.required_skills[:5]}  # Check top 5 required
        
        # Need at least 60% of top required skills
        matched = required & candidate_skills
        match_ratio = len(matched) / len(required) if required else 1.0
        
        if match_ratio >= 0.6:
            return HardFilterResult(
                filter_name="must_have_skills",
                passed=True,
                reason=f"Has {len(matched)}/{len(required)} critical skills",
                details={"matched": list(matched), "required": list(required)}
            )
        
        missing = required - matched
        return HardFilterResult(
            filter_name="must_have_skills",
            passed=False,
            reason=f"Missing critical skills: {', '.join(missing)}",
            details={"missing": list(missing)}
        )
    
    def check_exclude_keywords(self, jd: JDExtraction) -> HardFilterResult:
        """Check for excluded keywords."""
        if not self.job_prefs or not self.job_prefs.exclude_keywords:
            return HardFilterResult(
                filter_name="exclude_keywords",
                passed=True,
                reason="No exclude keywords set"
            )
        
        # Check title and description
        text_to_check = f"{jd.title} {jd.description_text or ''}".lower()
        
        for keyword in self.job_prefs.exclude_keywords:
            if keyword.lower() in text_to_check:
                return HardFilterResult(
                    filter_name="exclude_keywords",
                    passed=False,
                    reason=f"Contains excluded keyword: {keyword}"
                )
        
        return HardFilterResult(
            filter_name="exclude_keywords",
            passed=True,
            reason="No excluded keywords found"
        )


def check_hard_filters(profile: UserProfile, jd: JDExtraction) -> HardFiltersResult:
    """Convenience function to check all hard filters."""
    checker = HardFilterChecker(profile)
    return checker.check_all(jd)
```
```

---

## گام ۳: Overlap Scoring

### پرامپت Codex

```
Create Overlap Scoring in src/aria/core/matching/overlap_scoring.py:

Reference: Docs/Persian/matching-spec.md section 2.3

Implements Layer 2: Quantitative scoring (0-100).

```python
"""
Overlap Scoring for ARIA Matching.

Layer 2: Quantitative scoring based on:
- Skills overlap (40%)
- Experience match (25%)
- Education match (15%)
- Domain relevance (20%)
"""

from aria.config import get_settings
from aria.core.matching.schema import (
    JDExtraction,
    OverlapScores,
    SkillsEvidence,
    ExperienceEvidence,
    EducationEvidence,
    DomainEvidence,
)
from aria.core.user_context.schema import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


EDUCATION_LEVELS = {
    "phd": 5,
    "doctorate": 5,
    "masters": 4,
    "master": 4,
    "mba": 4,
    "bachelors": 3,
    "bachelor": 3,
    "bs": 3,
    "ba": 3,
    "associate": 2,
    "high_school": 1,
    "none": 0
}

RELATED_DOMAINS = {
    "fintech": ["finance", "banking", "payments"],
    "healthtech": ["healthcare", "medical", "biotech"],
    "edtech": ["education", "learning", "training"],
    "ecommerce": ["retail", "marketplace", "shopping"],
    "ai/ml": ["data science", "machine learning", "artificial intelligence"],
    "saas": ["software", "cloud", "b2b"],
}


class OverlapScorer:
    """
    Calculates overlap scores between job and profile.
    
    Returns weighted final score with detailed evidence.
    """
    
    def __init__(self, profile: UserProfile):
        self.profile = profile
        settings = get_settings()
        self.weights = settings.matching.weights
    
    def calculate_all(self, jd: JDExtraction) -> OverlapScores:
        """
        Calculate all overlap scores.
        
        Args:
            jd: Extracted job description
        
        Returns:
            OverlapScores with all evidence
        """
        # Calculate individual scores
        skills_evidence = self._calculate_skills(jd)
        experience_evidence = self._calculate_experience(jd)
        education_evidence = self._calculate_education(jd)
        domain_evidence = self._calculate_domain(jd)
        
        # Calculate weighted score
        weighted = (
            skills_evidence.score * self.weights["skills"] +
            experience_evidence.score * self.weights["experience"] +
            education_evidence.score * self.weights["education"] +
            domain_evidence.score * self.weights["domain"]
        )
        
        return OverlapScores(
            skills=skills_evidence,
            experience=experience_evidence,
            education=education_evidence,
            domain=domain_evidence,
            weighted_score=round(weighted, 1),
            skills_score=skills_evidence.score,
            experience_score=experience_evidence.score,
            education_score=education_evidence.score,
            domain_score=domain_evidence.score
        )
    
    def _calculate_skills(self, jd: JDExtraction) -> SkillsEvidence:
        """Calculate skills overlap score."""
        job_skills = set(s.lower() for s in jd.required_skills + jd.preferred_skills)
        candidate_skills = {s.name.lower(): s for s in self.profile.skills}
        candidate_skill_names = set(candidate_skills.keys())
        
        if not job_skills:
            return SkillsEvidence(
                score=100,
                exact_matches=[],
                semantic_matches={},
                missing_skills=[],
                extra_skills=list(candidate_skill_names),
                total_required=0,
                total_matched=0
            )
        
        # Exact matches
        exact_matches = job_skills & candidate_skill_names
        
        # Semantic matches (simplified - in production use embeddings)
        semantic_matches = {}
        remaining_job = job_skills - exact_matches
        remaining_candidate = candidate_skill_names - exact_matches
        
        for job_skill in remaining_job:
            for cand_skill in remaining_candidate:
                if self._is_semantic_match(job_skill, cand_skill):
                    semantic_matches[job_skill] = cand_skill
                    remaining_candidate.discard(cand_skill)
                    break
        
        # Calculate score
        total_matched = len(exact_matches) + len(semantic_matches)
        total_required = len(job_skills)
        
        score = (total_matched / total_required) * 100 if total_required > 0 else 100
        
        return SkillsEvidence(
            score=round(score, 1),
            exact_matches=list(exact_matches),
            semantic_matches=semantic_matches,
            missing_skills=list(job_skills - exact_matches - set(semantic_matches.keys())),
            extra_skills=list(candidate_skill_names - exact_matches),
            total_required=total_required,
            total_matched=total_matched
        )
    
    def _is_semantic_match(self, skill1: str, skill2: str) -> bool:
        """Check if two skills are semantically similar."""
        # Simplified matching - in production use embeddings
        synonyms = {
            "javascript": ["js", "ecmascript"],
            "typescript": ["ts"],
            "python": ["py"],
            "machine learning": ["ml", "ai"],
            "artificial intelligence": ["ai", "ml"],
            "kubernetes": ["k8s"],
            "postgresql": ["postgres", "psql"],
            "amazon web services": ["aws"],
            "google cloud": ["gcp"],
            "microsoft azure": ["azure"],
        }
        
        s1, s2 = skill1.lower(), skill2.lower()
        
        # Direct synonym check
        for main, syns in synonyms.items():
            if s1 == main and s2 in syns:
                return True
            if s2 == main and s1 in syns:
                return True
            if s1 in syns and s2 in syns:
                return True
        
        # Substring match for related skills
        if s1 in s2 or s2 in s1:
            return True
        
        return False
    
    def _calculate_experience(self, jd: JDExtraction) -> ExperienceEvidence:
        """Calculate experience match score."""
        candidate_years = self.profile.get_total_experience_years()
        
        required_min = jd.experience_min_years or 0
        required_max = jd.experience_max_years or 99
        
        # Determine fit
        if candidate_years < required_min:
            gap = required_min - candidate_years
            score = max(0, 100 - (gap * 20))  # -20 per missing year
            fit = "under_qualified"
        elif candidate_years > required_max + 3:
            gap = candidate_years - required_max
            score = max(60, 100 - (gap * 10))  # -10 per extra year, min 60
            fit = "over_qualified"
        else:
            score = 100
            fit = "good_fit"
        
        # Get relevant roles
        relevant_roles = []
        for exp in self.profile.experience:
            if jd.title and jd.title.lower() in exp.title.lower():
                relevant_roles.append(exp.title)
        
        return ExperienceEvidence(
            score=round(score, 1),
            required_range=f"{required_min}-{required_max} years",
            candidate_years=round(candidate_years, 1),
            fit=fit,
            relevant_roles=relevant_roles[:3]
        )
    
    def _calculate_education(self, jd: JDExtraction) -> EducationEvidence:
        """Calculate education match score."""
        # Get candidate's highest education
        candidate_level = "none"
        if self.profile.education:
            for edu in self.profile.education:
                level_key = edu.degree.lower().split()[0] if edu.degree else "none"
                if EDUCATION_LEVELS.get(level_key, 0) > EDUCATION_LEVELS.get(candidate_level, 0):
                    candidate_level = level_key
        
        # Get required level
        required_level = (jd.education_level or "none").lower()
        
        req_value = EDUCATION_LEVELS.get(required_level, 0)
        cand_value = EDUCATION_LEVELS.get(candidate_level, 0)
        
        if cand_value >= req_value:
            score = 100
        else:
            score = max(0, 100 - ((req_value - cand_value) * 25))
        
        # Field match bonus
        field_match = False
        if jd.education_field:
            for edu in self.profile.education:
                if edu.field_of_study and jd.education_field.lower() in edu.field_of_study.lower():
                    field_match = True
                    score = min(100, score + 10)
                    break
        
        return EducationEvidence(
            score=round(score, 1),
            required_level=required_level,
            candidate_level=candidate_level,
            field_match=field_match
        )
    
    def _calculate_domain(self, jd: JDExtraction) -> DomainEvidence:
        """Calculate domain/industry match score."""
        job_domain = (jd.industry or "").lower()
        
        if not job_domain:
            return DomainEvidence(
                score=100,
                match_type="no_requirement",
                job_domain="",
                candidate_domains=[]
            )
        
        # Get candidate's domains from experience
        candidate_domains = []
        for exp in self.profile.experience:
            if exp.company:
                candidate_domains.append(exp.company)
        
        # Check for exact match in experience
        for domain in candidate_domains:
            if job_domain in domain.lower():
                return DomainEvidence(
                    score=100,
                    match_type="exact",
                    job_domain=job_domain,
                    candidate_domains=candidate_domains,
                    matched_domain=domain
                )
        
        # Check for related domains
        related = []
        for main_domain, related_list in RELATED_DOMAINS.items():
            if job_domain in main_domain or main_domain in job_domain:
                for rel in related_list:
                    for cand in candidate_domains:
                        if rel in cand.lower():
                            related.append(rel)
        
        if related:
            return DomainEvidence(
                score=80,
                match_type="related",
                job_domain=job_domain,
                candidate_domains=candidate_domains,
                related_domains=related
            )
        
        return DomainEvidence(
            score=50,
            match_type="no_match",
            job_domain=job_domain,
            candidate_domains=candidate_domains
        )


def calculate_overlap_scores(profile: UserProfile, jd: JDExtraction) -> OverlapScores:
    """Convenience function for overlap scoring."""
    scorer = OverlapScorer(profile)
    return scorer.calculate_all(jd)
```
```

---

## گام ۴: LLM Justification

### پرامپت Codex

```
Create LLM Justification in src/aria/core/matching/llm_justification.py:

Layer 3: Qualitative analysis using LLM.

```python
"""
LLM Justification for ARIA Matching.

Layer 3: Qualitative analysis using LLM for:
- Contextual fit assessment
- Red flag detection
- Culture/values alignment
- Confidence adjustment
"""

from aria.core.llm import get_client
from aria.core.matching.schema import JDExtraction, LLMJustification, OverlapScores
from aria.core.user_context.schema import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


JUSTIFICATION_PROMPT = """You are an expert job matching analyst. Analyze the fit between this candidate and job.

## Job Description
Title: {job_title}
Company: {company}
Location: {location}
Required Skills: {required_skills}
Description: {description}

## Candidate Profile
Name: {candidate_name}
Headline: {headline}
Years of Experience: {experience_years}
Top Skills: {top_skills}
Current/Recent Role: {current_role}

## Initial Scores
- Skills Match: {skills_score}% (matched {matched_skills}, missing {missing_skills})
- Experience: {experience_score}% ({experience_fit})
- Education: {education_score}%
- Domain: {domain_score}%
- Overall: {overall_score}%

## Your Task
Analyze this match and provide:
1. **Reasoning**: Brief analysis of the fit (2-3 sentences)
2. **Confidence Adjustment**: Integer from -10 to +10
   - Positive if qualitative factors improve the match
   - Negative if you see red flags
3. **Red Flags**: List any concerns (max 3)
4. **Green Flags**: List any positives not captured in scores (max 3)
5. **Questions**: What would you ask in an interview? (max 2)

Respond in this exact JSON format:
{{
  "reasoning": "...",
  "confidence_adjustment": 0,
  "red_flags": [],
  "green_flags": [],
  "culture_fit_notes": "...",
  "questions": []
}}
"""


class LLMJustifier:
    """
    Uses LLM to provide qualitative match analysis.
    
    Adjusts confidence based on:
    - Context not captured by quantitative scores
    - Red flags in job description
    - Career trajectory analysis
    """
    
    def __init__(self):
        self.llm_client = get_client()
    
    async def justify(
        self,
        profile: UserProfile,
        jd: JDExtraction,
        scores: OverlapScores
    ) -> LLMJustification:
        """
        Get LLM justification for match.
        
        Args:
            profile: User profile
            jd: Job description
            scores: Overlap scores
        
        Returns:
            LLMJustification with analysis
        """
        # Build prompt
        prompt = JUSTIFICATION_PROMPT.format(
            job_title=jd.title,
            company=jd.company,
            location=jd.location or "Not specified",
            required_skills=", ".join(jd.required_skills[:10]),
            description=(jd.description_text or "")[:500],
            candidate_name=profile.display_name,
            headline=profile.headline or "Not specified",
            experience_years=round(profile.get_total_experience_years(), 1),
            top_skills=", ".join(s.name for s in profile.get_top_skills(10)),
            current_role=(
                f"{profile.get_current_position().title} at {profile.get_current_position().company}"
                if profile.get_current_position()
                else "Not currently employed"
            ),
            skills_score=scores.skills_score,
            matched_skills=", ".join(scores.skills.exact_matches[:5]),
            missing_skills=", ".join(scores.skills.missing_skills[:5]),
            experience_score=scores.experience_score,
            experience_fit=scores.experience.fit,
            education_score=scores.education_score,
            domain_score=scores.domain_score,
            overall_score=scores.weighted_score
        )
        
        try:
            response = await self.llm_client.generate(
                prompt=prompt,
                system="You are a job matching expert. Always respond in valid JSON.",
                temperature=0.3,
                max_tokens=500
            )
            
            # Parse response
            import json
            data = json.loads(response)
            
            return LLMJustification(
                reasoning=data.get("reasoning", "Analysis not available"),
                confidence_adjustment=max(-10, min(10, data.get("confidence_adjustment", 0))),
                red_flags=data.get("red_flags", [])[:3],
                green_flags=data.get("green_flags", [])[:3],
                culture_fit_notes=data.get("culture_fit_notes"),
                questions=data.get("questions", [])[:2]
            )
            
        except Exception as e:
            logger.error(f"LLM justification failed: {e}")
            return LLMJustification(
                reasoning="Unable to generate analysis",
                confidence_adjustment=0,
                red_flags=[],
                green_flags=[]
            )


async def get_llm_justification(
    profile: UserProfile,
    jd: JDExtraction,
    scores: OverlapScores
) -> LLMJustification:
    """Convenience function for LLM justification."""
    justifier = LLMJustifier()
    return await justifier.justify(profile, jd, scores)
```
```

---

## گام ۵: Main Matcher

### پرامپت Codex

```
Create Main Matcher in src/aria/core/matching/matcher.py:

Orchestrates all matching layers.

```python
"""
Main Matcher for ARIA.

Orchestrates:
1. Hard filters
2. Overlap scoring
3. LLM justification
4. Final decision
"""

import time
import uuid

from aria.config import get_settings
from aria.core.matching.schema import (
    JDExtraction,
    MatchEvidence,
    MatchResult,
    MatchDecision,
    get_label_for_score,
    get_decision_for_score,
)
from aria.core.matching.hard_filters import check_hard_filters
from aria.core.matching.overlap_scoring import calculate_overlap_scores
from aria.core.matching.llm_justification import get_llm_justification
from aria.core.user_context.schema import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class JobMatcher:
    """
    Main job matching engine.
    
    Runs all matching layers and produces final decision.
    """
    
    def __init__(self, profile: UserProfile):
        self.profile = profile
        settings = get_settings()
        self.config = settings.matching
    
    async def match(
        self,
        jd: JDExtraction,
        use_llm: bool = True
    ) -> MatchResult:
        """
        Match job to profile.
        
        Args:
            jd: Job description
            use_llm: Whether to use LLM justification
        
        Returns:
            MatchResult with decision
        """
        start_time = time.time()
        evidence_id = f"evidence_{uuid.uuid4().hex[:12]}"
        
        # Layer 1: Hard filters
        hard_filters = check_hard_filters(self.profile, jd)
        
        if not hard_filters.all_passed:
            # Skip without scoring
            evidence = MatchEvidence(
                evidence_id=evidence_id,
                job_ref=jd.job_id or jd.url or "unknown",
                profile_ref=self.profile.profile_id,
                jd=jd,
                hard_filters=hard_filters,
                overlap_scores=None,
                llm_justification=None,
                final_score=0,
                label=get_label_for_score(0),
                decision=MatchDecision.SKIP,
                processing_time_ms=int((time.time() - start_time) * 1000)
            )
            
            return self._to_result(evidence, hard_filters.get_failure_reasons())
        
        # Layer 2: Overlap scoring
        scores = calculate_overlap_scores(self.profile, jd)
        final_score = scores.weighted_score
        
        # Layer 3: LLM justification (optional)
        llm_result = None
        if use_llm and self.config.llm.enabled:
            llm_result = await get_llm_justification(self.profile, jd, scores)
            
            # Apply confidence adjustment
            final_score += llm_result.confidence_adjustment
            
            # Apply red flag penalty
            if llm_result.red_flags:
                final_score -= len(llm_result.red_flags) * 5
            
            final_score = max(0, min(100, final_score))
        
        # Determine decision
        decision = get_decision_for_score(
            final_score,
            hard_filters.all_passed,
            self.config.min_score_to_apply,
            self.config.min_score_to_auto_apply,
            self.config.review_band_min,
            self.config.review_band_max
        )
        
        # Build evidence
        evidence = MatchEvidence(
            evidence_id=evidence_id,
            job_ref=jd.job_id or jd.url or "unknown",
            profile_ref=self.profile.profile_id,
            jd=jd,
            hard_filters=hard_filters,
            overlap_scores=scores,
            llm_justification=llm_result,
            final_score=round(final_score, 1),
            label=get_label_for_score(final_score),
            decision=decision,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        # Store evidence
        await self._store_evidence(evidence)
        
        logger.info(
            "Match completed",
            job=jd.title,
            company=jd.company,
            score=final_score,
            decision=decision.value
        )
        
        return self._to_result(evidence, llm_result.red_flags if llm_result else [])
    
    def _to_result(
        self,
        evidence: MatchEvidence,
        red_flags: list[str]
    ) -> MatchResult:
        """Convert evidence to simplified result."""
        top_matches = []
        missing_critical = []
        
        if evidence.overlap_scores:
            top_matches = evidence.overlap_scores.skills.exact_matches[:5]
            missing_critical = evidence.overlap_scores.skills.missing_skills[:3]
        
        # Generate recommendation
        if evidence.decision == MatchDecision.AUTO_APPLY:
            recommendation = "Strong match - auto-applying"
        elif evidence.decision == MatchDecision.APPLY:
            recommendation = "Good match - recommended to apply"
        elif evidence.decision == MatchDecision.REVIEW:
            recommendation = "Moderate match - review recommended"
        else:
            if not evidence.hard_filters.all_passed:
                reasons = evidence.hard_filters.get_failure_reasons()
                recommendation = f"Skip - {reasons[0] if reasons else 'does not meet requirements'}"
            else:
                recommendation = "Skip - score below threshold"
        
        return MatchResult(
            score=evidence.final_score,
            label=evidence.label,
            decision=evidence.decision,
            evidence_ref=evidence.evidence_id,
            hard_filters_passed=evidence.hard_filters.all_passed,
            top_matches=top_matches,
            missing_critical=missing_critical,
            red_flags=red_flags,
            recommendation=recommendation
        )
    
    async def _store_evidence(self, evidence: MatchEvidence) -> None:
        """Store evidence for future reference."""
        # Store in memory or file system
        # Implementation depends on storage strategy
        pass


async def match_job(profile: UserProfile, jd: JDExtraction, use_llm: bool = True) -> MatchResult:
    """Convenience function for job matching."""
    matcher = JobMatcher(profile)
    return await matcher.match(jd, use_llm)
```
```

---

## گام ۶: Cover Letter Generator

### پرامپت Codex

```
Create Cover Letter Generator in src/aria/core/matching/cover_letter.py:

```python
"""
Cover Letter Generator for ARIA.

Generates personalized cover letters based on:
- Match evidence
- Job requirements
- Candidate highlights
"""

from aria.core.llm import get_client
from aria.core.matching.schema import MatchEvidence, JDExtraction
from aria.core.user_context.schema import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


COVER_LETTER_PROMPT = """Write a professional cover letter for this job application.

## Job
Title: {job_title}
Company: {company}
Key Requirements: {requirements}

## Candidate
Name: {name}
Current Role: {current_role}
Top Matching Skills: {matching_skills}
Years of Experience: {experience_years}

## Match Highlights
- Strengths: {strengths}
- Key differentiators: {differentiators}

## Instructions
- Keep it concise (3-4 paragraphs)
- Highlight the top matching skills
- Show enthusiasm for the company
- End with a call to action
- Professional but personable tone
- {language_instruction}

Write the cover letter now:
"""


class CoverLetterGenerator:
    """Generates personalized cover letters."""
    
    def __init__(self):
        self.llm_client = get_client()
    
    async def generate(
        self,
        profile: UserProfile,
        jd: JDExtraction,
        evidence: MatchEvidence | None = None,
        language: str = "en"
    ) -> str:
        """
        Generate cover letter.
        
        Args:
            profile: User profile
            jd: Job description
            evidence: Match evidence (optional)
            language: Output language (en/fa)
        
        Returns:
            Generated cover letter
        """
        # Extract highlights
        matching_skills = []
        strengths = []
        
        if evidence and evidence.overlap_scores:
            matching_skills = evidence.overlap_scores.skills.exact_matches[:5]
            if evidence.llm_justification:
                strengths = evidence.llm_justification.green_flags
        else:
            # Use profile skills that match job
            job_skills = set(s.lower() for s in jd.required_skills)
            for skill in profile.skills:
                if skill.name.lower() in job_skills:
                    matching_skills.append(skill.name)
        
        # Build prompt
        language_instruction = (
            "Write in Persian (Farsi)." if language == "fa"
            else "Write in English."
        )
        
        prompt = COVER_LETTER_PROMPT.format(
            job_title=jd.title,
            company=jd.company,
            requirements=", ".join(jd.required_skills[:5]),
            name=profile.display_name,
            current_role=(
                f"{profile.get_current_position().title} at {profile.get_current_position().company}"
                if profile.get_current_position()
                else profile.headline or "Professional"
            ),
            matching_skills=", ".join(matching_skills) or "Various relevant skills",
            experience_years=round(profile.get_total_experience_years(), 1),
            strengths=", ".join(strengths) if strengths else "Strong technical background",
            differentiators="Proven track record of delivering results",
            language_instruction=language_instruction
        )
        
        response = await self.llm_client.generate(
            prompt=prompt,
            temperature=0.7,
            max_tokens=800
        )
        
        return response.strip()


async def generate_cover_letter(
    profile: UserProfile,
    jd: JDExtraction,
    evidence: MatchEvidence | None = None,
    language: str = "en"
) -> str:
    """Convenience function for cover letter generation."""
    generator = CoverLetterGenerator()
    return await generator.generate(profile, jd, evidence, language)
```
```

---

## ✅ چک‌لیست تکمیل فاز

### کد
- [x] `src/aria/core/matching/schema.py` — All schemas
- [x] `src/aria/core/matching/hard_filters.py` — Layer 1
- [x] `src/aria/core/matching/overlap_scoring.py` — Layer 2
- [x] `src/aria/core/matching/llm_justification.py` — Layer 3
- [x] `src/aria/core/matching/matcher.py` — Main orchestrator
- [x] `src/aria/core/matching/cover_letter.py` — Cover letter generator
- [x] `src/aria/core/matching/calibration.py` — Threshold calibration
- [x] `src/aria/core/matching/job_ranker.py` — Job ranking

### تست
- [x] `tests/unit/matching/test_hard_filters.py`
- [x] `tests/unit/matching/test_overlap_scoring.py`
- [x] `tests/unit/matching/test_matcher.py`
- [x] `tests/integration/test_full_matching.py`

### Config
- [x] `config/matching.yaml`

---

## 📤 خروجی‌های فاز

پس از تکمیل این فاز:

1. **3-Layer Matching** — Hard filters + Scoring + LLM
2. **Evidence** — شواهد کامل برای هر تصمیم
3. **Cover Letters** — تولید خودکار cover letter
4. **Calibration** — تنظیم thresholds از outcomes
5. **Explainability** — توضیح کامل هر match

---

## 🔗 لینک فاز بعدی

[فاز ۲۹: MCP, Plugins, Router & Learning Safeguards →](phase-29-mcp-plugins-learning-guardrails.md)

---

## Production Readiness Addendum (2026-02-07)

### Backend/API hardening completed
- Added job search endpoint: `POST /api/jobs/search`
- Added explicit phase-28 re-match endpoint: `POST /api/jobs/match`
- Added cover-letter endpoint for core matching flow: `POST /api/jobs/cover-letter`
- Upgraded extract flow to optionally run phase-28 matching after extraction
- Normalized jobs API payload for UI consumption (`id`, `created_at`, `match_label`, `match_decision`, `recommendation`, `evidence_ref`)
- Added UI status alias mapping in API (`new`, `matched`, `rejected`) while preserving `pipeline_status`
- Persisted job status updates after apply attempts
- Main file: `src/aria/api/routes/jobs.py`

### UI integration completed
- Next.js jobs hook now parses normalized API shape and exposes phase-28 fields
- Added explicit `Run Match` action in Jobs page
- Job card now displays `matchLabel`, `matchDecision`, and recommendation
- Official UI target is Next.js/React (legacy Streamlit is out of scope for this phase)
- Updated files:
  - `frontend/src/hooks/use-jobs.ts`
  - `frontend/src/app/jobs/page.tsx`
  - `frontend/src/components/molecules/job-card.tsx`

### Lint/CI migration completed
- Migrated frontend lint command from `next lint` to ESLint CLI:
  - `frontend/package.json` -> `"lint": "eslint ."`
  - `frontend/eslint.config.mjs` using official Next flat configs:
    `eslint-config-next/core-web-vitals` + `eslint-config-next/typescript`
- Resolved blocking lint errors (`no-require-imports`, `react-hooks/set-state-in-effect`) in:
  - `frontend/src/app/settings/page.tsx`
  - `frontend/src/components/trust/trust-calibration-panel.tsx`
  - `frontend/src/components/onboarding/onboarding-provider.tsx`
  - `frontend/src/components/organisms/command-palette.tsx`

### Final warning cleanup completed
- Cleared all remaining frontend ESLint warnings (reduced from 26 warnings to 0 warnings).
- Replaced raw `<img>` usages with `next/image` in:
  - `frontend/src/components/organisms/hitl-decision-card.tsx`
  - `frontend/src/components/organisms/vision-panel.tsx`
- Removed unused imports/variables across frontend pages/components/hooks:
  - `frontend/src/app/analytics/page.tsx`
  - `frontend/src/app/artifacts/page.tsx`
  - `frontend/src/app/inspector/page.tsx`
  - `frontend/src/app/settings/page.tsx`
  - `frontend/src/components/atoms/degraded-banner.tsx`
  - `frontend/src/components/layout/top-bar.tsx`
  - `frontend/src/components/onboarding/onboarding-modal.tsx`
  - `frontend/src/components/organisms/activity-log.tsx`
  - `frontend/src/components/organisms/plan-steps.tsx`
  - `frontend/src/components/organisms/task-control-panel.tsx`
  - `frontend/src/components/trust/trust-calibration-panel.tsx`
  - `frontend/src/components/ui/select.tsx`
  - `frontend/src/hooks/use-outcomes.ts`
  - `frontend/src/hooks/use-teacher.ts`
  - `frontend/src/lib/date.ts`

### UI platform alignment (Next.js-only)
- Removed active Streamlit references from runtime/deployment paths.
- Updated production/runtime files to avoid Streamlit entrypoints:
  - `docker-compose.prod.yml` (removed `aria-ui` Streamlit service)
  - `Dockerfile` (`EXPOSE 8000` only)
  - `scripts/start_aria.ps1` (startup guidance now points to API + Next.js)
- Updated configuration defaults from `8501` to `3000` for UI host/port alignment:
  - `config/default.yaml`
  - `config/development.yaml`
  - `config/production.yaml`
  - `config/ui.yaml`
  - `config/api.yaml` (CORS origins)
  - `src/aria/config/ui.py`
  - `src/aria/config/settings.py`
  - `.env.example`
- Updated packaging/docs references:
  - `pyproject.toml` / `requirements.txt` (removed Streamlit from runtime deps)
  - `README.md` (UI documented as Next.js/React only)

### Tests/verification added and passed
- Added integration coverage for new jobs endpoints:
  - `tests/integration/test_jobs_routes.py`
- Added unit coverage for phase-28 calibration and ranker:
  - `tests/unit/matching/test_calibration.py`
  - `tests/unit/matching/test_job_ranker.py`
- Re-ran phase-28 focused tests and all passed:
  - `python -m pytest tests/unit/matching tests/integration/test_jobs_routes.py` (15 passed)
- Full backend test suite passed after changes.
- Frontend production build passed after changes.
