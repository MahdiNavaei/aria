import pytest

from aria.core.matching.overlap_scoring import OverlapScorer
from aria.core.matching.schema import JDExtraction
from aria.core.user_context.schema import Skill, UserProfile


def _profile() -> UserProfile:
    return UserProfile(
        profile_id="profile-2",
        user_id="user-2",
        display_name="Alex Doe",
        skills=[Skill(name="Python"), Skill(name="Django"), Skill(name="SQL")],
    )


def test_overlap_scoring_weights(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = _profile()
    jd = JDExtraction(
        title="Backend Engineer",
        company="TechCo",
        required_skills=["Python", "Django"],
        preferred_skills=["SQL"],
        experience_min_years=2,
        experience_max_years=5,
        education_level="bachelors",
        education_field="computer science",
        industry="SaaS",
    )

    scorer = OverlapScorer(profile)
    monkeypatch.setattr(scorer, "_semantic_match", lambda *args, **kwargs: {})
    scores = scorer.calculate_all(jd)

    assert scores.skills_score == 100
    assert scores.experience_score >= 60
    assert 0 <= scores.education_score <= 100
    assert 0 <= scores.domain_score <= 100
    assert 0 <= scores.weighted_score <= 100


def test_overlap_scoring_semantic_match_not_marked_as_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = UserProfile(
        profile_id="profile-3",
        user_id="user-3",
        display_name="Alex Doe",
        skills=[Skill(name="K8S")],
    )
    jd = JDExtraction(
        title="Platform Engineer",
        company="TechCo",
        required_skills=["Kubernetes"],
    )

    scorer = OverlapScorer(profile)
    monkeypatch.setattr(scorer, "_semantic_match", lambda *_args, **_kwargs: {"kubernetes": "k8s"})
    scores = scorer.calculate_all(jd)

    assert scores.skills.semantic_matches == {"kubernetes": "k8s"}
    assert "k8s" not in scores.skills.extra_skills
