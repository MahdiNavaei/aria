"""Failure pattern detector — spikes, recurring, cascades, degradation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.core.artifacts.schemas.failure import FailureCluster, FailureRecord, FailureSource
from aria.failures.clusterer import get_clusterer
from aria.failures.store import get_failure_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PatternType(str, Enum):
    SPIKE = "spike"
    RECURRING = "recurring"
    CASCADE = "cascade"
    DEGRADATION = "degradation"
    TIME_BASED = "time_based"
    COMPONENT_SPECIFIC = "component_specific"


class ConfidenceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DetectedPattern(BaseModel):
    pattern_id: str = Field(default_factory=lambda: f"pat-{datetime.now(UTC).timestamp():.0f}")
    pattern_type: PatternType
    name: str
    description: str
    confidence: ConfidenceLevel
    evidence: list[str] = Field(default_factory=list)
    related_clusters: list[str] = Field(default_factory=list)
    affected_sources: list[FailureSource] = Field(default_factory=list)
    suggested_action: str | None = None
    root_cause_hypothesis: str | None = None


class RootCauseSuggestion(BaseModel):
    suggestion_id: str
    pattern_id: str
    hypothesis: str
    likelihood: ConfidenceLevel
    supporting_evidence: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)


class PatternDetector:
    """Detect systematic patterns in failures."""

    def __init__(self) -> None:
        self._store = get_failure_store()
        self._clusterer = get_clusterer()
        self._patterns: dict[str, DetectedPattern] = {}

    def detect_patterns(self, hours: int = 24) -> list[DetectedPattern]:
        clusters = self._clusterer.cluster_recent(hours=hours)
        recent = self._store.get_recent(hours=hours, limit=10_000)

        found: list[DetectedPattern] = []
        found.extend(self._detect_spikes(recent, hours))
        found.extend(self._detect_recurring(clusters))
        found.extend(self._detect_cascades(recent))
        found.extend(self._detect_component_specific(clusters))
        found.extend(self._detect_degradation(recent, hours))
        found.extend(self._detect_time_based(recent))

        for p in found:
            self._patterns[p.pattern_id] = p
        logger.info("Pattern detection done", patterns=len(found))
        return found

    def get_pattern(self, pid: str) -> DetectedPattern | None:
        return self._patterns.get(pid)

    # ------------------------------------------------------------------

    @staticmethod
    def _detect_spikes(records: list[FailureRecord], hours: int) -> list[DetectedPattern]:
        if hours < 2 or len(records) < 5:
            return []
        now = datetime.now(UTC)
        recent_hour = [r for r in records if r.timestamp > now - timedelta(hours=1)]
        earlier = [r for r in records if r.timestamp <= now - timedelta(hours=1)]
        if not earlier:
            return []
        avg = len(earlier) / max(1, hours - 1)
        if avg > 0 and len(recent_hour) > avg * 3:
            return [DetectedPattern(
                pattern_type=PatternType.SPIKE,
                name="Failure Spike",
                description=f"Rate {len(recent_hour)}/hr vs avg {avg:.1f}/hr",
                confidence=ConfidenceLevel.HIGH if len(recent_hour) > avg * 5 else ConfidenceLevel.MEDIUM,
                evidence=[f"Recent: {len(recent_hour)}", f"Avg: {avg:.1f}/hr"],
                suggested_action="Investigate recent changes",
            )]
        return []

    @staticmethod
    def _detect_recurring(clusters: list[FailureCluster]) -> list[DetectedPattern]:
        out: list[DetectedPattern] = []
        for c in clusters:
            if c.failure_count >= 5:
                span = (c.last_seen - c.first_seen).total_seconds() / 3600
                if span >= 1:
                    out.append(DetectedPattern(
                        pattern_type=PatternType.RECURRING,
                        name=f"Recurring: {c.representative_message[:60]}",
                        description=f"{c.failure_count}x over {span:.1f}h",
                        confidence=ConfidenceLevel.HIGH,
                        evidence=[f"Count: {c.failure_count}", f"Span: {span:.1f}h"],
                        related_clusters=[c.cluster_id],
                        affected_sources=[c.source],
                        root_cause_hypothesis=f"Persistent issue in {c.source.value}",
                        suggested_action=f"Review {c.source.value} component",
                    ))
        return out

    @staticmethod
    def _detect_cascades(records: list[FailureRecord]) -> list[DetectedPattern]:
        by_trace: dict[str, list[FailureRecord]] = {}
        for r in records:
            if r.context and r.context.trace_id:
                by_trace.setdefault(r.context.trace_id, []).append(r)
        out: list[DetectedPattern] = []
        for tid, recs in by_trace.items():
            if len(recs) >= 3:
                cats = {r.category for r in recs}
                if len(cats) > 1:
                    out.append(DetectedPattern(
                        pattern_type=PatternType.CASCADE,
                        name=f"Cascade in {tid[:8]}",
                        description=f"{len(recs)} failures, {len(cats)} categories",
                        confidence=ConfidenceLevel.MEDIUM,
                        evidence=[f"Trace: {tid}", f"Categories: {[c.value for c in cats]}"],
                        root_cause_hypothesis=f"Initial {recs[0].category.value} failure caused cascade",
                        suggested_action="Review first failure as root cause",
                    ))
        return out

    @staticmethod
    def _detect_component_specific(clusters: list[FailureCluster]) -> list[DetectedPattern]:
        by_src: dict[FailureSource, list[FailureCluster]] = {}
        for c in clusters:
            by_src.setdefault(c.source, []).append(c)
        out: list[DetectedPattern] = []
        for src, cs in by_src.items():
            if len(cs) >= 2:
                total = sum(c.failure_count for c in cs)
                out.append(DetectedPattern(
                    pattern_type=PatternType.COMPONENT_SPECIFIC,
                    name=f"Component: {src.value}",
                    description=f"{len(cs)} clusters, {total} failures",
                    confidence=ConfidenceLevel.HIGH,
                    evidence=[f"Source: {src.value}", f"Clusters: {len(cs)}"],
                    affected_sources=[src],
                    related_clusters=[c.cluster_id for c in cs],
                    root_cause_hypothesis=f"Systemic issue in {src.value}",
                    suggested_action=f"Review {src.value} for bugs",
                ))
        return out

    @staticmethod
    def _detect_degradation(records: list[FailureRecord], hours: int) -> list[DetectedPattern]:
        """Detect gradual performance degradation (increasing failure rate over time).

        Uses a sliding window to compare recent vs older failure rates.
        Based on AgentDebug degradation detection pattern.
        """
        if len(records) < 6:
            return []

        now = datetime.now(UTC)
        mid = now - timedelta(hours=hours / 2)

        older = [r for r in records if r.timestamp < mid]
        newer = [r for r in records if r.timestamp >= mid]

        if not older:
            return []

        older_rate = len(older) / max(1, hours / 2)
        newer_rate = len(newer) / max(1, hours / 2)

        # Degradation: newer rate significantly higher than older
        if newer_rate > older_rate * 1.5 and newer_rate > 2:
            return [DetectedPattern(
                pattern_type=PatternType.DEGRADATION,
                name="Performance Degradation",
                description=f"Failure rate increased from {older_rate:.1f}/hr to {newer_rate:.1f}/hr",
                confidence=ConfidenceLevel.MEDIUM if newer_rate > older_rate * 2 else ConfidenceLevel.LOW,
                evidence=[
                    f"Older period: {len(older)} failures ({older_rate:.1f}/hr)",
                    f"Recent period: {len(newer)} failures ({newer_rate:.1f}/hr)",
                    f"Increase: {((newer_rate / max(0.1, older_rate)) - 1) * 100:.0f}%",
                ],
                root_cause_hypothesis="System performance degrading over time",
                suggested_action="Check resource utilization, memory leaks, or service dependencies",
            )]
        return []

    @staticmethod
    def _detect_time_based(records: list[FailureRecord]) -> list[DetectedPattern]:
        """Detect time-based failure patterns (e.g., failures clustering at specific hours).

        Groups failures by hour-of-day to find temporal patterns.
        """
        if len(records) < 10:
            return []

        # Group by hour of day
        hour_counts: dict[int, int] = {}
        for r in records:
            hour = r.timestamp.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1

        if not hour_counts:
            return []

        avg = sum(hour_counts.values()) / max(1, len(hour_counts))
        patterns: list[DetectedPattern] = []

        # Find hours with significantly more failures
        for hour, count in hour_counts.items():
            if count > avg * 2.5 and count >= 3:
                patterns.append(DetectedPattern(
                    pattern_type=PatternType.TIME_BASED,
                    name=f"Time-Based Pattern: {hour:02d}:00",
                    description=f"{count} failures clustered around {hour:02d}:00 ({avg:.1f} avg/hour)",
                    confidence=ConfidenceLevel.MEDIUM,
                    evidence=[
                        f"Hour {hour:02d}: {count} failures",
                        f"Average: {avg:.1f} failures/hour",
                    ],
                    root_cause_hypothesis=f"Recurring issue at {hour:02d}:00 - check scheduled tasks or traffic patterns",
                    suggested_action="Investigate what happens at this time (cron jobs, traffic spikes, rate limits)",
                ))

        return patterns
