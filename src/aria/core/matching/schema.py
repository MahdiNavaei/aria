"""Matching schemas for ARIA."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class MatchDecision(str, Enum):
    """Match decision."""

    APPLY = "apply"
    AUTO_APPLY = "auto_apply"
    SKIP = "skip"
    REVIEW = "review"


class MatchLabel(str, Enum):
    """Match quality label."""

    STRONG = "strong"
    GOOD = "good"
    MODERATE = "moderate"
    WEAK = "weak"
    POOR = "poor"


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
        """Get reasons for failed filters."""
        return [r.reason for r in self.results if not r.passed and r.reason]


class SkillsEvidence(BaseModel):
    """Evidence for skills matching."""

    score: float
    exact_matches: list[str]
    semantic_matches: dict[str, str]
    missing_skills: list[str]
    extra_skills: list[str]
    total_required: int
    total_matched: int


class ExperienceEvidence(BaseModel):
    """Evidence for experience matching."""

    score: float
    required_range: str
    candidate_years: float
    fit: str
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
    match_type: str
    job_domain: str
    candidate_domains: list[str]
    matched_domain: str | None = None
    related_domains: list[str] = Field(default_factory=list)


class LLMJustification(BaseModel):
    """LLM analysis result."""

    reasoning: str
    confidence_adjustment: int = Field(ge=-10, le=10)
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

    weighted_score: float
    skills_score: float = Field(ge=0, le=100)
    experience_score: float = Field(ge=0, le=100)
    education_score: float = Field(ge=0, le=100)
    domain_score: float = Field(ge=0, le=100)


class JDExtraction(BaseModel):
    """Extracted job description data."""

    job_id: str | None = None
    url: str | None = None

    title: str
    company: str
    location: str | None = None
    remote: bool = False

    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    experience_min_years: int | None = None
    experience_max_years: int | None = None
    education_level: str | None = None
    education_field: str | None = None

    seniority: str | None = None
    job_type: str | None = None
    industry: str | None = None

    requires_sponsorship: bool | None = None
    security_clearance: bool = False

    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None

    description_text: str | None = None

    extracted_at: datetime = Field(default_factory=_utcnow_naive)


class MatchEvidence(BaseModel):
    """Complete match evidence."""

    evidence_id: str
    job_ref: str
    profile_ref: str
    jd: JDExtraction

    hard_filters: HardFiltersResult
    overlap_scores: OverlapScores | None = None
    llm_justification: LLMJustification | None = None

    final_score: float
    label: MatchLabel
    decision: MatchDecision

    created_at: datetime = Field(default_factory=_utcnow_naive)
    processing_time_ms: int | None = None


class MatchResult(BaseModel):
    """Simplified match result for API."""

    score: float
    label: MatchLabel
    decision: MatchDecision
    evidence_ref: str

    hard_filters_passed: bool
    top_matches: list[str]
    missing_critical: list[str]
    red_flags: list[str]

    recommendation: str


def get_label_for_score(score: float) -> MatchLabel:
    """Get label for score."""
    if score >= 90:
        return MatchLabel.STRONG
    if score >= 80:
        return MatchLabel.GOOD
    if score >= 70:
        return MatchLabel.MODERATE
    if score >= 60:
        return MatchLabel.WEAK
    return MatchLabel.POOR


def get_decision_for_score(
    score: float,
    hard_filters_passed: bool,
    min_score: int = 75,
    auto_apply_score: int = 90,
    review_min: int = 60,
    review_max: int = 89,
) -> MatchDecision:
    """Get decision based on score and filters."""
    if not hard_filters_passed:
        return MatchDecision.SKIP

    if score >= auto_apply_score:
        return MatchDecision.AUTO_APPLY
    if score >= min_score:
        return MatchDecision.APPLY
    if review_min <= score <= review_max:
        return MatchDecision.REVIEW
    return MatchDecision.SKIP
