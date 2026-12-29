import pytest

import aria.core.matching.matcher as matcher_module
from aria.core.matching.schema import (
    DomainEvidence,
    EducationEvidence,
    ExperienceEvidence,
    HardFiltersResult,
    JDExtraction,
    LLMJustification,
    MatchDecision,
    SkillsEvidence,
)
from aria.core.matching.overlap_scoring import OverlapScores
from aria.core.user_context.schema import UserProfile


@pytest.mark.asyncio
async def test_matcher_skips_on_hard_filter(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = UserProfile(profile_id="p1", user_id="u1", display_name="Sam")
    jd = JDExtraction(title="Dev", company="Co")

    matcher = matcher_module.JobMatcher(profile)
    monkeypatch.setattr(
        matcher_module,
        "check_hard_filters",
        lambda *_: HardFiltersResult(all_passed=False, results=[], failed_filters=["visa"]),
    )

    result = await matcher.match(jd, use_llm=False)

    assert result.decision == MatchDecision.SKIP
    assert result.hard_filters_passed is False


@pytest.mark.asyncio
async def test_matcher_with_llm_adjustment(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = UserProfile(profile_id="p2", user_id="u2", display_name="Nora")
    jd = JDExtraction(title="Dev", company="Co")

    scores = OverlapScores(
        skills=SkillsEvidence(
            score=80,
            exact_matches=["python"],
            semantic_matches={},
            missing_skills=[],
            extra_skills=[],
            total_required=1,
            total_matched=1,
        ),
        experience=ExperienceEvidence(
            score=90,
            required_range="2-4 years",
            candidate_years=3,
            fit="good_fit",
        ),
        education=EducationEvidence(
            score=100,
            required_level="bachelors",
            candidate_level="masters",
            field_match=True,
        ),
        domain=DomainEvidence(
            score=80,
            match_type="related",
            job_domain="saas",
            candidate_domains=["saas"],
        ),
        weighted_score=85,
        skills_score=80,
        experience_score=90,
        education_score=100,
        domain_score=80,
    )

    monkeypatch.setattr(
        matcher_module,
        "check_hard_filters",
        lambda *_: HardFiltersResult(all_passed=True, results=[], failed_filters=[]),
    )
    monkeypatch.setattr(matcher_module, "calculate_overlap_scores", lambda *_: scores)
    async def _fake_justification(*_args, **_kwargs) -> LLMJustification:
        return LLMJustification(
            reasoning="good",
            confidence_adjustment=5,
            red_flags=[],
            green_flags=[],
        )

    monkeypatch.setattr(matcher_module, "get_llm_justification", _fake_justification)

    matcher = matcher_module.JobMatcher(profile)
    result = await matcher.match(jd, use_llm=True)

    assert result.score >= 85
    assert result.decision in {MatchDecision.APPLY, MatchDecision.AUTO_APPLY}


@pytest.mark.asyncio
async def test_matcher_stores_evidence_when_hard_filter_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile = UserProfile(profile_id="p3", user_id="u3", display_name="Lea")
    jd = JDExtraction(title="Dev", company="Co")

    monkeypatch.setattr(
        matcher_module,
        "check_hard_filters",
        lambda *_: HardFiltersResult(all_passed=False, results=[], failed_filters=["location"]),
    )

    matcher = matcher_module.JobMatcher(profile)
    calls: list[object] = []

    async def _fake_store(evidence) -> None:
        calls.append(evidence)

    monkeypatch.setattr(matcher, "_store_evidence", _fake_store)

    result = await matcher.match(jd, use_llm=False)

    assert result.decision == MatchDecision.SKIP
    assert len(calls) == 1
