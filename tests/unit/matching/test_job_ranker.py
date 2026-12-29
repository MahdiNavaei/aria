import pytest

from aria.core.matching.job_ranker import JobRanker
from aria.core.matching.schema import JDExtraction, MatchDecision, MatchResult, get_label_for_score
from aria.core.user_context.schema import UserProfile


@pytest.mark.asyncio
async def test_job_ranker_sorts_by_score_and_forwards_use_llm() -> None:
    profile = UserProfile(profile_id="profile-rank", user_id="user-rank", display_name="Rank User")
    ranker = JobRanker(profile)

    jobs = [
        JDExtraction(title="job-low", company="A"),
        JDExtraction(title="job-high", company="B"),
    ]
    scores_by_title = {"job-low": 62.0, "job-high": 91.0}
    seen_use_llm: list[bool] = []

    async def _fake_match(jd: JDExtraction, use_llm: bool = True) -> MatchResult:
        seen_use_llm.append(use_llm)
        score = scores_by_title[jd.title]
        return MatchResult(
            score=score,
            label=get_label_for_score(score),
            decision=MatchDecision.APPLY,
            evidence_ref=f"ev-{jd.title}",
            hard_filters_passed=True,
            top_matches=[],
            missing_critical=[],
            red_flags=[],
            recommendation="ok",
        )

    ranker.matcher.match = _fake_match  # type: ignore[method-assign]

    ranked = await ranker.rank(jobs, use_llm=False)

    assert [item.jd.title for item in ranked] == ["job-high", "job-low"]
    assert seen_use_llm == [False, False]
