"""Teacher Feedback System for ARIA."""

from __future__ import annotations

from aria.teacher.analyzer import AnalysisBatch, TeacherAnalyzer, get_teacher_analyzer
from aria.teacher.client import TeacherClient, get_teacher_client
from aria.teacher.contract import (
    FeedbackConfidence,
    FeedbackIssue,
    FeedbackSuggestion,
    FeedbackVerdict,
    IssueSeverity,
    IssueType,
    TeacherFeedback,
)
from aria.teacher.rules import LearningAction, LearningDecision, PromotionRules, get_promotion_rules
from aria.teacher.judge import JudgeDecision, TogetherJudgeClient
from aria.teacher.ladder import EvaluationLadderPolicy, LadderContext, LadderResult
from aria.teacher.structured_contract import TeacherCritique, parse_teacher_critique
from aria.teacher.trigger_engine import (
    RunTraceSnapshot,
    TeacherRequestType,
    TeacherTriggerEngine,
    TriggerDecision,
)

__all__ = [
    "AnalysisBatch",
    "FeedbackConfidence",
    "FeedbackIssue",
    "FeedbackSuggestion",
    "FeedbackVerdict",
    "EvaluationLadderPolicy",
    "IssueSeverity",
    "IssueType",
    "JudgeDecision",
    "LadderContext",
    "LadderResult",
    "LearningAction",
    "LearningDecision",
    "PromotionRules",
    "RunTraceSnapshot",
    "TeacherCritique",
    "TeacherRequestType",
    "TeacherTriggerEngine",
    "TeacherAnalyzer",
    "TeacherClient",
    "TeacherFeedback",
    "TogetherJudgeClient",
    "TriggerDecision",
    "get_promotion_rules",
    "get_teacher_analyzer",
    "get_teacher_client",
    "parse_teacher_critique",
]
