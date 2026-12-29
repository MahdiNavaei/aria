import pytest

from aria.core.matching.matcher import match_job
from aria.core.matching.schema import JDExtraction, MatchDecision
from aria.core.user_context.schema import Skill, UserProfile


@pytest.mark.asyncio
async def test_full_matching_pipeline_no_llm() -> None:
    profile = UserProfile(
        profile_id="profile-int",
        user_id="user-int",
        display_name="Mina",
        skills=[Skill(name="Python"), Skill(name="Django"), Skill(name="SQL")],
    )
    jd = JDExtraction(
        title="Backend Engineer",
        company="TechCo",
        required_skills=["Python", "Django"],
        preferred_skills=[],
        experience_min_years=1,
        experience_max_years=5,
    )

    result = await match_job(profile, jd, use_llm=False)

    assert result.decision in {MatchDecision.APPLY, MatchDecision.AUTO_APPLY, MatchDecision.REVIEW}
    assert result.score >= 0
