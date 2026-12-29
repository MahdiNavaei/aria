"""Cover letter generator for ARIA."""

from __future__ import annotations

from aria.core.llm import Message, ModelRole, get_llm_client
from aria.core.matching.schema import JDExtraction, MatchEvidence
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

    def __init__(self) -> None:
        self.llm_client = get_llm_client()

    async def generate(
        self,
        profile: UserProfile,
        jd: JDExtraction,
        evidence: MatchEvidence | None = None,
        language: str = "en",
    ) -> str:
        matching_skills: list[str] = []
        strengths: list[str] = []

        if evidence and evidence.overlap_scores:
            matching_skills = evidence.overlap_scores.skills.exact_matches[:5]
            if evidence.llm_justification:
                strengths = evidence.llm_justification.green_flags
        else:
            job_skills = {s.lower() for s in jd.required_skills}
            for skill in profile.skills:
                if skill.name.lower() in job_skills:
                    matching_skills.append(skill.name)

        language_instruction = "Write in Persian (Farsi)." if language == "fa" else "Write in English."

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
            language_instruction=language_instruction,
        )

        response = await self.llm_client.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.7,
            max_tokens=800,
        )

        return response.content.strip()


async def generate_cover_letter(
    profile: UserProfile,
    jd: JDExtraction,
    evidence: MatchEvidence | None = None,
    language: str = "en",
) -> str:
    return await CoverLetterGenerator().generate(profile, jd, evidence, language)
