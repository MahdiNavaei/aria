"""In-memory failure store with indexing."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureRecord,
    FailureSource,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FailureStore:
    """Store and query failure records with multi-index lookups."""

    def __init__(self, max_records: int = 10_000, retention_hours: int = 72) -> None:
        self._records: dict[str, FailureRecord] = {}
        self._by_sig: dict[str, list[str]] = defaultdict(list)
        self._by_cat: dict[FailureCategory, list[str]] = defaultdict(list)
        self._by_src: dict[FailureSource, list[str]] = defaultdict(list)
        self._by_trace: dict[str, list[str]] = defaultdict(list)
        self._max = max_records
        self._retention_h = retention_hours

    def store(self, record: FailureRecord) -> str:
        self._cleanup()
        self._records[record.failure_id] = record
        if record.signature:
            self._by_sig[record.signature].append(record.failure_id)
        self._by_cat[record.category].append(record.failure_id)
        self._by_src[record.source].append(record.failure_id)
        if record.context and record.context.trace_id:
            self._by_trace[record.context.trace_id].append(record.failure_id)
        return record.failure_id

    def get(self, failure_id: str) -> FailureRecord | None:
        return self._records.get(failure_id)

    def get_by_signature(self, sig: str) -> list[FailureRecord]:
        return [self._records[fid] for fid in self._by_sig.get(sig, []) if fid in self._records]

    def get_by_category(self, cat: FailureCategory, since: datetime | None = None) -> list[FailureRecord]:
        recs = [self._records[fid] for fid in self._by_cat.get(cat, []) if fid in self._records]
        return [r for r in recs if r.timestamp >= since] if since else recs

    def get_by_source(self, src: FailureSource, since: datetime | None = None) -> list[FailureRecord]:
        recs = [self._records[fid] for fid in self._by_src.get(src, []) if fid in self._records]
        return [r for r in recs if r.timestamp >= since] if since else recs

    def get_for_trace(self, trace_id: str) -> list[FailureRecord]:
        return [self._records[fid] for fid in self._by_trace.get(trace_id, []) if fid in self._records]

    def get_recent(self, hours: int = 24, limit: int = 100) -> list[FailureRecord]:
        since = datetime.now(UTC) - timedelta(hours=hours)
        recs = sorted(
            (r for r in self._records.values() if r.timestamp >= since),
            key=lambda r: r.timestamp,
            reverse=True,
        )
        return recs[:limit]

    def count_by_signature(self, since: datetime | None = None, min_count: int = 2) -> list[tuple[str, int]]:
        since = since or (datetime.now(UTC) - timedelta(hours=24))
        counts: dict[str, int] = {}
        for sig, ids in self._by_sig.items():
            n = sum(1 for fid in ids if fid in self._records and self._records[fid].timestamp >= since)
            if n >= min_count:
                counts[sig] = n
        return sorted(counts.items(), key=lambda x: x[1], reverse=True)

    def _cleanup(self) -> None:
        cutoff = datetime.now(UTC) - timedelta(hours=self._retention_h)
        old = [fid for fid, r in self._records.items() if r.timestamp < cutoff]
        for fid in old:
            self._records.pop(fid, None)
        if len(self._records) > self._max:
            excess = sorted(self._records.items(), key=lambda x: x[1].timestamp)
            for fid, _ in excess[: len(self._records) - self._max]:
                self._records.pop(fid, None)


_store: FailureStore | None = None


def get_failure_store() -> FailureStore:
    global _store  # noqa: PLW0603
    if _store is None:
        _store = FailureStore()
    return _store
