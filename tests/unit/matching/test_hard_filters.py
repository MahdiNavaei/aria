import pytest

from aria.core.matching.hard_filters import check_hard_filters
from aria.core.matching.schema import JDExtraction
from aria.core.user_context.schema import JobPreferences, Location, Skill, UserProfile


def _profile() -> UserProfile:
    return UserProfile(
        profile_id="profile-1",
        user_id="user-1",
        display_name="Jane Doe",
        location=Location(
            city="Tehran",
            country="IR",
            acceptable_locations=["Tehran", "Remote"],
            remote_preference="hybrid",
        ),
        skills=[Skill(name="Python"), Skill(name="Django"), Skill(name="PostgreSQL")],
        job_preferences=JobPreferences(
            seniority_levels=["mid", "senior"],
            exclude_keywords=["intern"],
            needs_sponsorship=False,
        ),
    )


def test_hard_filters_pass_for_remote() -> None:
    profile = _profile()
    jd = JDExtraction(
        title="Backend Engineer",
        company="TechCo",
        location="New York",
        remote=True,
        required_skills=["Python", "Django"],
        seniority="mid",
        requires_sponsorship=False,
        description_text="Remote role",
    )

    result = check_hard_filters(profile, jd)
    assert result.all_passed is True


def test_hard_filters_fail_missing_skills() -> None:
    profile = _profile()
    jd = JDExtraction(
        title="Backend Engineer",
        company="TechCo",
        location="Tehran",
        remote=False,
        required_skills=["Python", "Go", "Kubernetes"],
        seniority="mid",
        requires_sponsorship=False,
        description_text="On-site role",
    )

    result = check_hard_filters(profile, jd)
    assert result.all_passed is False
    assert "must_have_skills" in result.failed_filters
