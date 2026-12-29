"""Overlap scoring for ARIA matching."""

from __future__ import annotations

from aria.config import get_settings
from aria.core.matching.schema import (
    DomainEvidence,
    EducationEvidence,
    ExperienceEvidence,
    JDExtraction,
    OverlapScores,
    SkillsEvidence,
)
from aria.core.user_context.schema import UserProfile
from aria.core.memory.embedder import get_embedder
from aria.utils.logging import get_logger

logger = get_logger(__name__)

EDUCATION_LEVELS: dict[str, int] = {
    "phd": 5,
    "doctorate": 5,
    "masters": 4,
    "master": 4,
    "bachelors": 3,
    "bachelor": 3,
    "associate": 2,
    "high_school": 1,
    "none": 0,
}

RELATED_DOMAINS: dict[str, list[str]] = {
    "saas": ["b2b", "software", "cloud"],
    "fintech": ["banking", "payments", "financial"],
    "healthcare": ["health", "medtech", "biotech"],
    "ecommerce": ["retail", "marketplace"],
    "ai": ["machine learning", "data", "ml"],
}


class OverlapScorer:
    """Calculate weighted overlap score for a job and profile."""

    def __init__(self, profile: UserProfile) -> None:
        self.profile = profile
        self.embedder = get_embedder()
        self.config = get_settings().matching

    def calculate_all(self, jd: JDExtraction) -> OverlapScores:
        skills = self._skills_score(jd)
        experience = self._experience_score(jd)
        education = self._education_score(jd)
        domain = self._domain_score(jd)

        weights = self.config.weights
        weighted_score = (
            skills.score * weights.skills
            + experience.score * weights.experience
            + education.score * weights.education
            + domain.score * weights.domain
        )

        return OverlapScores(
            skills=skills,
            experience=experience,
            education=education,
            domain=domain,
            weighted_score=round(weighted_score, 1),
            skills_score=skills.score,
            experience_score=experience.score,
            education_score=education.score,
            domain_score=domain.score,
        )

    def _skills_score(self, jd: JDExtraction) -> SkillsEvidence:
        job_skills = _normalize_skills(jd.required_skills + jd.preferred_skills)
        candidate_skills = _normalize_skills([s.name for s in self.profile.skills])

        if not job_skills:
            return SkillsEvidence(
                score=100,
                exact_matches=[],
                semantic_matches={},
                missing_skills=[],
                extra_skills=list(candidate_skills),
                total_required=0,
                total_matched=0,
            )

        exact_matches = sorted(job_skills & candidate_skills)
        remaining_job = sorted(job_skills - set(exact_matches))
        remaining_candidate = sorted(candidate_skills - set(exact_matches))

        semantic_matches: dict[str, str] = {}
        if remaining_job and remaining_candidate:
            semantic_matches = self._semantic_match(remaining_job, remaining_candidate)

        matched_total = len(exact_matches) + len(semantic_matches)
        total_required = len(job_skills)
        score = round((matched_total / total_required) * 100, 1) if total_required else 100

        missing = list(set(remaining_job) - set(semantic_matches.keys()))
        semantic_candidate_matches = set(semantic_matches.values())
        extras = list(candidate_skills - set(exact_matches) - semantic_candidate_matches)

        return SkillsEvidence(
            score=score,
            exact_matches=exact_matches,
            semantic_matches=semantic_matches,
            missing_skills=sorted(missing),
            extra_skills=sorted(extras),
            total_required=total_required,
            total_matched=matched_total,
        )

    def _semantic_match(self, job_skills: list[str], candidate_skills: list[str]) -> dict[str, str]:
        matches: dict[str, str] = {}
        try:
            candidates = candidate_skills[:50]
            for skill in job_skills[:20]:
                scored = self.embedder.find_most_similar(skill, candidates, top_k=1)
                if scored:
                    _, candidate, sim = scored[0]
                    if sim >= 0.85:
                        matches[skill] = candidate
        except Exception as exc:  # noqa: BLE001
            logger.warning("Semantic match failed", error=str(exc))
        return matches

    def _experience_score(self, jd: JDExtraction) -> ExperienceEvidence:
        min_years = jd.experience_min_years or 0
        max_years = jd.experience_max_years or 99
        candidate_years = round(self.profile.get_total_experience_years(), 2)

        if candidate_years < min_years:
            gap = min_years - candidate_years
            score = max(0, 100 - (gap * 20))
            fit = "under_qualified"
        elif candidate_years > max_years + 3:
            gap = candidate_years - max_years
            score = max(60, 100 - (gap * 10))
            fit = "over_qualified"
        else:
            score = 100
            fit = "good_fit"

        relevant_roles = [exp.title for exp in self.profile.experience[:3]]

        return ExperienceEvidence(
            score=round(score, 1),
            required_range=f"{min_years}-{max_years} years",
            candidate_years=candidate_years,
            fit=fit,
            relevant_roles=relevant_roles,
        )

    def _education_score(self, jd: JDExtraction) -> EducationEvidence:
        required = (jd.education_level or "none").lower()
        candidate_level = _highest_education_level(self.profile.education)

        required_level = EDUCATION_LEVELS.get(required, 0)
        candidate_rank = EDUCATION_LEVELS.get(candidate_level, 0)

        if candidate_rank >= required_level:
            level_score = 100
        else:
            level_score = max(0, 100 - ((required_level - candidate_rank) * 25))

        required_field = (jd.education_field or "").lower()
        candidate_field = _best_field(self.profile.education)
        field_match = False
        if required_field and candidate_field:
            field_match = required_field in candidate_field.lower() or candidate_field.lower() in required_field

        score = min(100, level_score + (10 if field_match else 0))

        return EducationEvidence(
            score=round(score, 1),
            required_level=required or "none",
            candidate_level=candidate_level,
            field_match=field_match,
            institution_prestige=None,
        )

    def _domain_score(self, jd: JDExtraction) -> DomainEvidence:
        job_domain = (jd.industry or "").lower()
        if not job_domain:
            return DomainEvidence(
                score=100,
                match_type="no_requirement",
                job_domain="",
                candidate_domains=[],
            )

        candidate_domains = _candidate_domains(self.profile)

        for domain in candidate_domains:
            if job_domain in domain.lower():
                return DomainEvidence(
                    score=100,
                    match_type="exact",
                    job_domain=job_domain,
                    candidate_domains=candidate_domains,
                    matched_domain=domain,
                )

        related = []
        for main_domain, related_list in RELATED_DOMAINS.items():
            if job_domain in main_domain or main_domain in job_domain:
                related.extend([
                    rel for rel in related_list if any(rel in cand.lower() for cand in candidate_domains)
                ])

        if related:
            return DomainEvidence(
                score=80,
                match_type="related",
                job_domain=job_domain,
                candidate_domains=candidate_domains,
                related_domains=sorted(set(related)),
            )

        return DomainEvidence(
            score=50,
            match_type="no_match",
            job_domain=job_domain,
            candidate_domains=candidate_domains,
        )


def _normalize_skills(skills: list[str]) -> set[str]:
    normalized = set()
    for skill in skills:
        cleaned = skill.strip().lower()
        if cleaned:
            normalized.add(cleaned)
    return normalized


def _highest_education_level(education: list) -> str:
    if not education:
        return "none"
    highest = "none"
    highest_score = 0
    for edu in education:
        degree = getattr(edu, "degree", "").lower()
        rank = EDUCATION_LEVELS.get(degree, 0)
        if rank > highest_score:
            highest = degree
            highest_score = rank
    return highest


def _best_field(education: list) -> str:
    if not education:
        return ""
    return next((edu.field_of_study or "" for edu in education if edu.field_of_study), "")


def _candidate_domains(profile: UserProfile) -> list[str]:
    domains = []
    for exp in profile.experience:
        if exp.company:
            domains.append(exp.company)
    prefs = profile.job_preferences
    if prefs and prefs.target_industries:
        domains.extend(prefs.target_industries)
    return domains


def calculate_overlap_scores(profile: UserProfile, jd: JDExtraction) -> OverlapScores:
    """Convenience function for overlap scoring."""
    return OverlapScorer(profile).calculate_all(jd)
