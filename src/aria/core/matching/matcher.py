"""Main matcher for ARIA."""

from __future__ import annotations

import time
import uuid

from aria.config import get_settings
from aria.core.matching.schema import (
    JDExtraction,
    MatchDecision,
    MatchEvidence,
    MatchResult,
    get_decision_for_score,
    get_label_for_score,
)
from aria.core.artifacts import ArtifactType, get_artifact_store
from aria.core.matching.hard_filters import check_hard_filters
from aria.core.matching.llm_justification import get_llm_justification
from aria.core.matching.overlap_scoring import calculate_overlap_scores
from aria.core.user_context.schema import UserProfile
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class JobMatcher:
    """Main job matching engine."""

    def __init__(self, profile: UserProfile) -> None:
        self.profile = profile
        self.config = get_settings().matching

    async def match(self, jd: JDExtraction, use_llm: bool = True) -> MatchResult:
        start_time = time.time()
        evidence_id = f"evidence_{uuid.uuid4().hex[:12]}"

        hard_filters = check_hard_filters(self.profile, jd)
        if not hard_filters.all_passed:
            evidence = MatchEvidence(
                evidence_id=evidence_id,
                job_ref=jd.job_id or jd.url or "unknown",
                profile_ref=self.profile.profile_id,
                jd=jd,
                hard_filters=hard_filters,
                overlap_scores=None,
                llm_justification=None,
                final_score=0,
                label=get_label_for_score(0),
                decision=MatchDecision.SKIP,
                processing_time_ms=int((time.time() - start_time) * 1000),
            )
            await self._store_evidence(evidence)
            return self._to_result(evidence, hard_filters.get_failure_reasons())

        scores = calculate_overlap_scores(self.profile, jd)
        final_score = scores.weighted_score

        llm_result = None
        if use_llm and self.config.llm.enabled:
            llm_result = await get_llm_justification(self.profile, jd, scores)
            adjustment_cap = self.config.llm.confidence_adjustment_max
            adjustment = max(-adjustment_cap, min(adjustment_cap, llm_result.confidence_adjustment))
            final_score += adjustment
            if llm_result.red_flags:
                final_score -= min(self.config.llm.red_flag_penalty, len(llm_result.red_flags) * 5)
            final_score = max(0, min(100, final_score))

        decision = get_decision_for_score(
            final_score,
            hard_filters.all_passed,
            self.config.min_score_to_apply,
            self.config.min_score_to_auto_apply,
            self.config.review_band_min,
            self.config.review_band_max,
        )

        evidence = MatchEvidence(
            evidence_id=evidence_id,
            job_ref=jd.job_id or jd.url or "unknown",
            profile_ref=self.profile.profile_id,
            jd=jd,
            hard_filters=hard_filters,
            overlap_scores=scores,
            llm_justification=llm_result,
            final_score=round(final_score, 1),
            label=get_label_for_score(final_score),
            decision=decision,
            processing_time_ms=int((time.time() - start_time) * 1000),
        )

        await self._store_evidence(evidence)

        logger.info(
            "Match completed",
            job=jd.title,
            company=jd.company,
            score=final_score,
            decision=decision.value,
        )

        red_flags = llm_result.red_flags if llm_result else []
        return self._to_result(evidence, red_flags)

    def _to_result(self, evidence: MatchEvidence, red_flags: list[str]) -> MatchResult:
        top_matches: list[str] = []
        missing_critical: list[str] = []

        if evidence.overlap_scores:
            top_matches = evidence.overlap_scores.skills.exact_matches[:5]
            missing_critical = evidence.overlap_scores.skills.missing_skills[:3]

        if evidence.decision == MatchDecision.AUTO_APPLY:
            recommendation = "Strong match - auto-applying"
        elif evidence.decision == MatchDecision.APPLY:
            recommendation = "Good match - recommended to apply"
        elif evidence.decision == MatchDecision.REVIEW:
            recommendation = "Moderate match - review recommended"
        else:
            if not evidence.hard_filters.all_passed:
                reasons = evidence.hard_filters.get_failure_reasons()
                recommendation = f"Skip - {reasons[0] if reasons else 'does not meet requirements'}"
            else:
                recommendation = "Skip - score below threshold"

        return MatchResult(
            score=evidence.final_score,
            label=evidence.label,
            decision=evidence.decision,
            evidence_ref=evidence.evidence_id,
            hard_filters_passed=evidence.hard_filters.all_passed,
            top_matches=top_matches,
            missing_critical=missing_critical,
            red_flags=red_flags,
            recommendation=recommendation,
        )

    async def _store_evidence(self, evidence: MatchEvidence) -> None:
        try:
            store = get_artifact_store()
            content = evidence.model_dump(mode="json")
            await store.store(
                artifact_type=ArtifactType.SNAPSHOT,
                artifact_id=evidence.evidence_id,
                content=content,
                semantic_name="match_evidence",
                scope="matching",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to store match evidence", error=str(exc))


async def match_job(profile: UserProfile, jd: JDExtraction, use_llm: bool = True) -> MatchResult:
    return await JobMatcher(profile).match(jd, use_llm)
