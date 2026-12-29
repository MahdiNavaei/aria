"""Job ranking utilities."""

from __future__ import annotations

from dataclasses import dataclass

from aria.core.matching.matcher import JobMatcher
from aria.core.matching.schema import JDExtraction, MatchResult
from aria.core.user_context.schema import UserProfile


@dataclass
class RankedJob:
    jd: JDExtraction
    result: MatchResult


class JobRanker:
    """Ranks jobs for a profile using matching score."""

    def __init__(self, profile: UserProfile) -> None:
        self.matcher = JobMatcher(profile)

    async def rank(self, jobs: list[JDExtraction], *, use_llm: bool = True) -> list[RankedJob]:
        ranked: list[RankedJob] = []
        for jd in jobs:
            result = await self.matcher.match(jd, use_llm=use_llm)
            ranked.append(RankedJob(jd=jd, result=result))
        ranked.sort(key=lambda item: item.result.score, reverse=True)
        return ranked


async def rank_jobs(profile: UserProfile, jobs: list[JDExtraction], *, use_llm: bool = True) -> list[RankedJob]:
    """Convenience function to rank jobs."""
    return await JobRanker(profile).rank(jobs, use_llm=use_llm)
