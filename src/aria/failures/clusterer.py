"""Fingerprint-based failure clusterer."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from aria.core.artifacts.schemas.failure import FailureCluster, FailureRecord
from aria.failures.store import get_failure_store
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FailureClusterer:
    """Group similar failures by signature into clusters."""

    def __init__(self) -> None:
        self._store = get_failure_store()
        self._clusters: dict[str, FailureCluster] = {}

    def cluster_recent(self, hours: int = 24, min_size: int = 2) -> list[FailureCluster]:
        since = datetime.now(UTC) - timedelta(hours=hours)
        sig_counts = self._store.count_by_signature(since=since, min_count=min_size)

        clusters: list[FailureCluster] = []
        for sig, _ in sig_counts:
            recs = [r for r in self._store.get_by_signature(sig) if r.timestamp >= since]
            if len(recs) >= min_size:
                cluster = self._build_cluster(sig, recs)
                clusters.append(cluster)
                self._clusters[cluster.cluster_id] = cluster

        clusters.sort(key=lambda c: c.failure_count, reverse=True)
        logger.info("Clustering complete", clusters=len(clusters))
        return clusters

    def get_cluster(self, cluster_id: str) -> FailureCluster | None:
        return self._clusters.get(cluster_id)

    @staticmethod
    def _build_cluster(sig: str, recs: list[FailureRecord]) -> FailureCluster:
        rep = recs[0]
        return FailureCluster(
            signature=sig,
            category=rep.category,
            source=rep.source,
            representative_failure_id=rep.failure_id,
            representative_message=rep.error_message,
            failure_count=len(recs),
            first_seen=min(r.timestamp for r in recs),
            last_seen=max(r.timestamp for r in recs),
            affected_traces=list({r.context.trace_id for r in recs if r.context and r.context.trace_id}),
        )


_clusterer: FailureClusterer | None = None


def get_clusterer() -> FailureClusterer:
    global _clusterer  # noqa: PLW0603
    if _clusterer is None:
        _clusterer = FailureClusterer()
    return _clusterer
