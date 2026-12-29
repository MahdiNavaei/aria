"""Failure analyzer — coordinates classification, clustering, and patterns."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.core.artifacts.schemas.failure import FailureCluster, FailureRecord
from aria.failures.classifier import FailureClassifier
from aria.failures.clusterer import get_clusterer
from aria.failures.patterns import ConfidenceLevel, DetectedPattern, PatternType, RootCauseSuggestion
from aria.failures.store import get_failure_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FailureAnalysisReport(BaseModel):
    report_id: str = Field(default_factory=lambda: f"report-{datetime.now(UTC).timestamp():.0f}")
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    analysis_window_hours: int

    total_failures: int = 0
    unique_signatures: int = 0

    clusters: list[FailureCluster] = Field(default_factory=list)
    top_cluster: FailureCluster | None = None

    patterns: list[DetectedPattern] = Field(default_factory=list)
    suggestions: list[RootCauseSuggestion] = Field(default_factory=list)

    health_score: float = 1.0
    health_summary: str = ""


class FailureAnalyzer:
    """Main entry point: record failures and generate analysis reports."""

    def __init__(self) -> None:
        self._classifier = FailureClassifier()
        self._store = get_failure_store()
        self._clusterer = get_clusterer()

    async def record_failure(
        self,
        error_message: str,
        error_type: str = "Error",
        stack_trace: str | None = None,
        context: dict[str, Any] | None = None,
        component: str | None = None,
    ) -> FailureRecord:
        record = self._classifier.classify(error_message, error_type, stack_trace, context, component)
        self._store.store(record)
        return record

    async def analyze(self, hours: int = 24) -> FailureAnalysisReport:
        from aria.failures.patterns import PatternDetector  # noqa: PLC0415

        recent = self._store.get_recent(hours=hours, limit=10_000)
        clusters = self._clusterer.cluster_recent(hours=hours)
        detector = PatternDetector()
        patterns = detector.detect_patterns(hours=hours)
        suggestions = self._make_suggestions(clusters, patterns)
        health, summary = self._health(recent, clusters, patterns)

        report = FailureAnalysisReport(
            analysis_window_hours=hours,
            total_failures=len(recent),
            unique_signatures=len({r.signature for r in recent if r.signature}),
            clusters=clusters,
            top_cluster=clusters[0] if clusters else None,
            patterns=patterns,
            suggestions=suggestions,
            health_score=health,
            health_summary=summary,
        )
        logger.info("Analysis done", failures=len(recent), clusters=len(clusters), health=f"{health:.2f}")
        return report

    @staticmethod
    def _make_suggestions(clusters: list[FailureCluster], patterns: list[DetectedPattern]) -> list[RootCauseSuggestion]:
        out: list[RootCauseSuggestion] = []
        for p in patterns:
            if p.root_cause_hypothesis:
                out.append(RootCauseSuggestion(
                    suggestion_id=f"sug-{p.pattern_id}",
                    pattern_id=p.pattern_id,
                    hypothesis=p.root_cause_hypothesis,
                    likelihood=p.confidence,
                    supporting_evidence=p.evidence,
                    recommended_actions=[p.suggested_action] if p.suggested_action else [],
                ))
        for c in clusters[:3]:
            if c.failure_count >= 5:
                out.append(RootCauseSuggestion(
                    suggestion_id=f"sug-c-{c.cluster_id[:8]}",
                    pattern_id="",
                    hypothesis=f"Recurring {c.category.value} in {c.source.value}",
                    likelihood=ConfidenceLevel.MEDIUM,
                    supporting_evidence=[f"{c.failure_count}x", c.representative_message[:100]],
                    recommended_actions=[f"Review {c.source.value}"],
                ))
        return out

    @staticmethod
    def _health(recent: list[FailureRecord], clusters: list[FailureCluster], patterns: list[DetectedPattern]) -> tuple[float, str]:
        score = 1.0
        issues: list[str] = []
        if len(recent) > 100:
            score -= 0.2
            issues.append(f"High volume ({len(recent)})")
        elif len(recent) > 50:
            score -= 0.1
        if len(clusters) > 10:
            score -= 0.2
            issues.append(f"Many clusters ({len(clusters)})")
        elif len(clusters) > 5:
            score -= 0.1
        if any(p.pattern_type == PatternType.SPIKE for p in patterns):
            score -= 0.3
            issues.append("Spike")
        if any(p.pattern_type == PatternType.CASCADE for p in patterns):
            score -= 0.2
            issues.append("Cascade")
        score = max(0.0, min(1.0, score))
        if score >= 0.8:
            summary = "Good"
        elif score >= 0.5:
            summary = f"Degraded: {', '.join(issues)}"
        else:
            summary = f"Poor: {', '.join(issues)}"
        return score, summary


_analyzer: FailureAnalyzer | None = None


def get_analyzer() -> FailureAnalyzer:
    global _analyzer  # noqa: PLW0603
    if _analyzer is None:
        _analyzer = FailureAnalyzer()
    return _analyzer
