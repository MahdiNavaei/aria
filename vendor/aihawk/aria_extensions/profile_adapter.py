"""Profile adapter for AIHawk integration."""

from __future__ import annotations

from typing import Any

from aria.plugins.job_apply.models.profile import JobPreferences, JobType, UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ProfileAdapter:
    """Adapt ARIA UserProfile to AIHawk profile format."""

    def to_aihawk_profile(self, profile: UserProfile) -> dict[str, Any]:
        """Convert ARIA UserProfile to AIHawk format."""
        first_name, surname = self._split_name(profile.full_name)
        city, country = self._split_location(profile.location)
        requires_sponsorship = bool(
            getattr(profile.preferences, "requires_sponsorship", False),
        )

        languages_payload: list[dict[str, Any]] = []
        languages = getattr(profile, "languages", None)
        if languages:
            for language in languages:
                name = getattr(language, "name", None)
                level = getattr(language, "level", None)
                if name:
                    languages_payload.append({"language": name, "proficiency": level})

        skills = profile.primary_skills or profile.skills

        payload = {
            "personal_information": {
                "name": first_name,
                "surname": surname,
                "email": profile.email,
                "phone": profile.phone or "",
                "linkedin": profile.linkedin_url or "",
                "github": profile.github_url or "",
                "website": profile.portfolio_url or "",
                "city": city,
                "country": country,
            },
            "self_identification": {
                "gender": None,
                "pronouns": None,
                "veteran": False,
                "disability": False,
                "ethnicity": None,
            },
            "legal_authorization": {
                "eu_work_authorization": not requires_sponsorship,
                "us_work_authorization": not requires_sponsorship,
                "requires_visa": requires_sponsorship,
                "legally_allowed_to_work": True,
                "requires_sponsorship": requires_sponsorship,
            },
            "work_preferences": {
                "remote_work": profile.preferences.remote_ok,
                "in_person_work": profile.preferences.on_site_ok,
                "open_to_relocation": False,
                "willing_to_complete_assessments": True,
                "willing_to_undergo_background_check": True,
            },
            "education_details": [
                {
                    "degree": edu.degree,
                    "university": edu.institution,
                    "field_of_study": edu.field,
                    "graduation_year": edu.graduation_year,
                    "gpa": str(edu.gpa) if edu.gpa else None,
                }
                for edu in profile.education
            ],
            "experience_details": [
                {
                    "position": exp.title,
                    "company": exp.company,
                    "start_date": exp.start_date.strftime("%Y-%m"),
                    "end_date": exp.end_date.strftime("%Y-%m") if exp.end_date else "Present",
                    "description": exp.description,
                    "key_responsibilities": exp.achievements or [],
                }
                for exp in profile.experiences
            ],
            "projects": [],
            "skills": skills,
            "languages": languages_payload,
        }

        logger.debug("Profile adapted for AIHawk", skills=len(skills))
        return payload

    def to_aihawk_config(self, preferences: JobPreferences) -> dict[str, Any]:
        """Convert ARIA JobPreferences to AIHawk job search config."""
        levels = getattr(preferences, "seniority_levels", None)
        return {
            "remote": preferences.remote_ok,
            "hybrid": preferences.hybrid_ok,
            "onsite": preferences.on_site_ok,
            "experience_level": self._map_experience_level(levels),
            "job_types": self._map_job_types(preferences.job_types),
            "date_posted": "month",
            "positions": preferences.titles or [],
            "locations": preferences.locations or [],
            "distance": 50,
            "company_blacklist": preferences.excluded_companies or [],
        }

    def _split_name(self, full_name: str) -> tuple[str, str]:
        parts = (full_name or "").strip().split()
        if not parts:
            return "", ""
        if len(parts) == 1:
            return parts[0], ""
        return parts[0], " ".join(parts[1:])

    def _split_location(self, location: str | None) -> tuple[str, str]:
        if not location:
            return "", ""
        parts = [part.strip() for part in location.split(",") if part.strip()]
        if len(parts) >= 2:
            return parts[0], parts[-1]
        return parts[0], ""

    def _map_experience_level(self, levels: list[str] | None) -> list[str]:
        """Map ARIA experience levels to AIHawk format."""
        if not levels:
            return ["entry", "mid", "senior"]

        mapping = {
            "entry": "entry",
            "junior": "entry",
            "mid": "mid",
            "senior": "senior",
            "lead": "senior",
            "manager": "executive",
            "director": "executive",
            "executive": "executive",
        }

        return list({mapping.get(level.lower(), "mid") for level in levels})

    def _map_job_types(self, types: list[JobType] | list[str] | None) -> list[str]:
        """Map ARIA job types to AIHawk format."""
        if not types:
            return ["full-time"]

        mapping = {
            "full_time": "full-time",
            "full-time": "full-time",
            "part_time": "part-time",
            "part-time": "part-time",
            "contract": "contract",
            "temporary": "temporary",
            "internship": "internship",
            "remote": "remote",
            "hybrid": "hybrid",
            "on_site": "onsite",
            "on-site": "onsite",
            "onsite": "onsite",
        }

        normalized: list[str] = []
        for job_type in types:
            value = job_type.value if isinstance(job_type, JobType) else str(job_type)
            normalized.append(mapping.get(value.lower(), "full-time"))
        return normalized
