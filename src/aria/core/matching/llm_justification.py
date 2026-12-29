"""LLM justification layer for matching."""

from __future__ import annotations

import json

from aria.core.llm import Message, ModelRole, get_llm_client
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
1. Reasoning (2-3 sentences)
2. Confidence Adjustment: integer from -10 to +10
3. Red Flags (max 3)
4. Green Flags (max 3)
5. Questions (max 2)

Respond in this exact JSON format:
{
  "reasoning": "...",
  "confidence_adjustment": 0,
  "red_flags": [],
  "green_flags": [],
  "culture_fit_notes": "...",
  "questions": []
}
"""


class LLMJustifier:
    """Uses LLM for qualitative match analysis."""

    def __init__(self) -> None:
        self.llm_client = get_llm_client()

    async def justify(self, profile: UserProfile, jd: JDExtraction, scores: OverlapScores) -> LLMJustification:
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
            overall_score=scores.weighted_score,
        )

        try:
            response = await self.llm_client.generate(
                [Message(role="user", content=prompt)],
                role=ModelRole.ML,
                temperature=0.3,
                max_tokens=500,
            )

            data = json.loads(response.content)
            return LLMJustification(
                reasoning=data.get("reasoning", "Analysis not available"),
                confidence_adjustment=max(-10, min(10, int(data.get("confidence_adjustment", 0)))),
                red_flags=(data.get("red_flags") or [])[:3],
                green_flags=(data.get("green_flags") or [])[:3],
                culture_fit_notes=data.get("culture_fit_notes"),
                questions=(data.get("questions") or [])[:2],
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("LLM justification failed", error=str(exc))
            return LLMJustification(
                reasoning="Unable to generate analysis",
                confidence_adjustment=0,
                red_flags=[],
                green_flags=[],
            )


async def get_llm_justification(profile: UserProfile, jd: JDExtraction, scores: OverlapScores) -> LLMJustification:
    """Convenience function for LLM justification."""
    return await LLMJustifier().justify(profile, jd, scores)
