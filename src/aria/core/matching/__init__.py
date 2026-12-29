"""Matching package exports."""

from aria.core.matching.calibration import CalibrationReport, calibrate_thresholds
from aria.core.matching.cover_letter import CoverLetterGenerator, generate_cover_letter
from aria.core.matching.hard_filters import HardFilterChecker, check_hard_filters
from aria.core.matching.job_ranker import JobRanker, RankedJob, rank_jobs
from aria.core.matching.llm_justification import LLMJustifier, get_llm_justification
from aria.core.matching.matcher import JobMatcher, match_job
from aria.core.matching.overlap_scoring import OverlapScorer, calculate_overlap_scores
from aria.core.matching.schema import (
    DomainEvidence,
    EducationEvidence,
    ExperienceEvidence,
    HardFilterResult,
    HardFiltersResult,
    JDExtraction,
    LLMJustification,
    MatchDecision,
    MatchEvidence,
    MatchLabel,
    MatchResult,
    OverlapScores,
    SkillsEvidence,
    get_decision_for_score,
    get_label_for_score,
)

__all__ = [
    "CalibrationReport",
    "calibrate_thresholds",
    "CoverLetterGenerator",
    "generate_cover_letter",
    "HardFilterChecker",
    "check_hard_filters",
    "JobRanker",
    "RankedJob",
    "rank_jobs",
    "LLMJustifier",
    "get_llm_justification",
    "JobMatcher",
    "match_job",
    "OverlapScorer",
    "calculate_overlap_scores",
    "DomainEvidence",
    "EducationEvidence",
    "ExperienceEvidence",
    "HardFilterResult",
    "HardFiltersResult",
    "JDExtraction",
    "LLMJustification",
    "MatchDecision",
    "MatchEvidence",
    "MatchLabel",
    "MatchResult",
    "OverlapScores",
    "SkillsEvidence",
    "get_decision_for_score",
    "get_label_for_score",
]
