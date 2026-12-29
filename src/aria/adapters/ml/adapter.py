"""Deterministic ML capability adapter for Hand.

Hand must never call LLMs. This adapter only uses deterministic matching/parsing
helpers and explicit heuristics.
"""

from __future__ import annotations

import re
from typing import Any

from aria.core.hand.capability import (
    Capability,
    CapabilityAdapter,
    CapabilityCategory,
    CapabilityResult,
    ExecutionContext,
)
from aria.core.matching import JDExtraction, MatchResult, generate_cover_letter, match_job
from aria.core.user_context.schema import Skill, SkillLevel, UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class MLAdapter(CapabilityAdapter):
    """Deterministic adapter for ML-like capabilities."""

    @property
    def category(self) -> CapabilityCategory:
        return CapabilityCategory.ML

    @property
    def capabilities(self) -> list[Capability]:
        return [
            Capability.ML_MATCH_JOB,
            Capability.ML_GENERATE_COVER_LETTER,
            Capability.ML_EXTRACT_JOB_INFO,
        ]

    async def initialize(self) -> None:
        """No-op initialize."""

    async def cleanup(self) -> None:
        """No-op cleanup."""

    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,  # noqa: ARG002
    ) -> CapabilityResult:
        try:
            if capability == Capability.ML_MATCH_JOB:
                return await self._match_job(parameters)
            if capability == Capability.ML_GENERATE_COVER_LETTER:
                return await self._generate_cover_letter(parameters)
            if capability == Capability.ML_EXTRACT_JOB_INFO:
                return await self._extract_job_info(parameters)
            return CapabilityResult.fail(f"Unknown capability: {capability}")
        except Exception as exc:  # noqa: BLE001
            logger.exception("ML deterministic execution failed")
            return CapabilityResult.fail(str(exc))

    async def _match_job(self, params: dict[str, Any]) -> CapabilityResult:
        job_data = params.get("job_data", {})
        profile_data = params.get("profile", {})
        profile = _coerce_profile(profile_data)
        jd = _coerce_job(job_data)
        result = await match_job(profile, jd, use_llm=False)
        payload = _result_to_payload(result)
        payload["deterministic_mode"] = True
        return CapabilityResult.ok(payload)

    async def _generate_cover_letter(self, params: dict[str, Any]) -> CapabilityResult:
        job_data = params.get("job_data", {})
        profile_data = params.get("profile", {})
        language = str(params.get("language", "en") or "en")
        profile = _coerce_profile(profile_data)
        jd = _coerce_job(job_data)
        letter = await generate_cover_letter(profile, jd, None, language=language)
        return CapabilityResult.ok(
            {
                "cover_letter": letter,
                "word_count": len(letter.split()),
                "deterministic_mode": True,
            },
        )

    async def _extract_job_info(self, params: dict[str, Any]) -> CapabilityResult:
        text = str(params.get("text") or "")
        if not text:
            return CapabilityResult.fail("text required for deterministic extraction")

        title = _first_match(text, [r"(?im)^title\s*:\s*(.+)$", r"(?im)^position\s*:\s*(.+)$"])
        company = _first_match(text, [r"(?im)^company\s*:\s*(.+)$", r"(?im)^employer\s*:\s*(.+)$"])
        location = _first_match(text, [r"(?im)^location\s*:\s*(.+)$"])
        job_type = _first_match(text, [r"(?im)^job\s*type\s*:\s*(.+)$", r"(?im)^employment\s*type\s*:\s*(.+)$"])
        years = _first_match(text, [r"(?im)(\d+\+?\s*years?)\s+of\s+experience"])
        skills = _collect_skills(text)

        return CapabilityResult.ok(
            {
                "title": title or "Unknown",
                "company": company or "Unknown",
                "location": location,
                "job_type": job_type,
                "experience_required": years,
                "skills_required": skills,
                "description_excerpt": text[:800],
                "deterministic_mode": True,
            },
        )


def _first_match(text: str, patterns: list[str]) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            value = str(match.group(1) or "").strip()
            if value:
                return value[:180]
    return None


def _collect_skills(text: str) -> list[str]:
    pool = {
        "python",
        "sql",
        "docker",
        "kubernetes",
        "aws",
        "gcp",
        "azure",
        "javascript",
        "typescript",
        "react",
        "django",
        "flask",
        "fastapi",
        "redis",
        "kafka",
        "postgresql",
        "mongodb",
    }
    lowered = text.lower()
    found = [skill for skill in sorted(pool) if skill in lowered]
    return found[:20]


def _coerce_profile(profile_data: Any) -> UserProfile:
    if isinstance(profile_data, UserProfile):
        return profile_data
    if isinstance(profile_data, dict):
        return _normalize_profile_payload(profile_data)
    raise ValueError("Unsupported profile payload")


def _normalize_profile_payload(profile_data: dict[str, Any]) -> UserProfile:
    payload = dict(profile_data or {})
    skills_raw = payload.get("skills") or []
    normalized_skills: list[Skill] = []
    for item in skills_raw:
        if isinstance(item, Skill):
            normalized_skills.append(item)
        elif isinstance(item, dict):
            normalized_skills.append(Skill.model_validate(item))
        else:
            name = str(item or "").strip()
            if name:
                normalized_skills.append(Skill(name=name, level=SkillLevel.INTERMEDIATE))

    display_name = (
        str(payload.get("display_name") or "").strip()
        or str(payload.get("full_name") or "").strip()
        or str(payload.get("name") or "").strip()
    )
    email = str(payload.get("email") or "").strip() or None
    if not display_name and email:
        display_name = email.split("@", maxsplit=1)[0].strip()
    if not display_name:
        display_name = "Anonymous"

    normalized: dict[str, Any] = {
        "profile_id": str(payload.get("profile_id") or "adhoc-profile"),
        "user_id": str(payload.get("user_id") or "adhoc-user"),
        "display_name": display_name,
        "skills": normalized_skills,
    }
    optional_keys = (
        "headline",
        "summary",
        "email",
        "phone",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "location",
        "experience",
        "education",
        "certifications",
        "languages",
        "job_preferences",
        "resume_file_path",
        "cover_letter_template",
        "source",
    )
    for key in optional_keys:
        if key in payload and payload[key] is not None:
            normalized[key] = payload[key]
    return UserProfile.model_validate(normalized)


def _coerce_job(job_data: Any) -> JDExtraction:
    if isinstance(job_data, JDExtraction):
        return job_data
    if not isinstance(job_data, dict):
        raise ValueError("Unsupported job payload")

    def to_list(value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v) for v in value if str(v).strip()]
        if isinstance(value, str):
            return [v.strip() for v in value.split(",") if v.strip()]
        return [str(value)]

    description = job_data.get("description") or job_data.get("description_text") or ""
    requirements = job_data.get("requirements") or job_data.get("skills_required") or job_data.get("required_skills")
    required_skills = to_list(requirements)
    preferred_skills = to_list(job_data.get("preferred_skills") or job_data.get("skills_preferred"))

    experience_min = _safe_int(job_data.get("experience_min_years") or job_data.get("min_years"))
    experience_max = _safe_int(job_data.get("experience_max_years") or job_data.get("max_years"))

    location = job_data.get("location")
    remote = bool(job_data.get("remote", False))
    if isinstance(location, str) and "remote" in location.lower():
        remote = True

    return JDExtraction(
        job_id=job_data.get("job_id") or job_data.get("id"),
        url=job_data.get("url") or job_data.get("job_url"),
        title=job_data.get("title") or job_data.get("job_title") or "Unknown",
        company=job_data.get("company") or job_data.get("company_name") or "Unknown",
        location=location,
        remote=remote,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        experience_min_years=experience_min,
        experience_max_years=experience_max,
        education_level=job_data.get("education_level"),
        education_field=job_data.get("education_field"),
        seniority=job_data.get("seniority"),
        job_type=job_data.get("job_type"),
        industry=job_data.get("industry"),
        requires_sponsorship=job_data.get("requires_sponsorship"),
        security_clearance=bool(job_data.get("security_clearance", False)),
        salary_min=_safe_float(job_data.get("salary_min")),
        salary_max=_safe_float(job_data.get("salary_max")),
        salary_currency=job_data.get("salary_currency"),
        description_text=description,
    )


def _safe_int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _result_to_payload(result: MatchResult) -> dict[str, Any]:
    return {
        "score": result.score,
        "label": result.label.value,
        "decision": result.decision.value,
        "evidence_ref": result.evidence_ref,
        "hard_filters_passed": result.hard_filters_passed,
        "top_matches": result.top_matches,
        "missing_critical": result.missing_critical,
        "red_flags": result.red_flags,
        "recommendation": result.recommendation,
    }
