"""Tests for the Failure Taxonomy system."""

from __future__ import annotations

import pytest

import aria.failures.store as _sm
import aria.failures.clusterer as _cm
import aria.failures.analyzer as _am

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureContext,
    FailureRecord,
    FailureSeverity,
    FailureSource,
)
from aria.failures.classifier import FailureClassifier, classify_failure
from aria.failures.store import FailureStore
from aria.failures.clusterer import FailureClusterer
from aria.failures.patterns import PatternDetector, PatternType
from aria.failures.analyzer import FailureAnalyzer


@pytest.fixture(autouse=True)
def _reset():
    _sm._store = None
    _cm._clusterer = None
    _am._analyzer = None
    yield
    _sm._store = None
    _cm._clusterer = None
    _am._analyzer = None


# ---------------------------------------------------------------------------
# Classifier
# ---------------------------------------------------------------------------


def test_classify_ui_element() -> None:
    rec = classify_failure("Element not found: #apply-btn", component="hand")
    assert rec.category == FailureCategory.UI_ELEMENT
    assert rec.source == FailureSource.HAND
    assert rec.signature is not None


def test_classify_network() -> None:
    rec = classify_failure("Connection refused to api.example.com")
    assert rec.category == FailureCategory.NETWORK


def test_classify_timeout() -> None:
    rec = classify_failure("Operation timed out after 30s")
    assert rec.category == FailureCategory.TIMEOUT


def test_classify_permission() -> None:
    rec = classify_failure("Permission denied: cannot access /etc/shadow")
    assert rec.category == FailureCategory.PERMISSION
    assert rec.severity == FailureSeverity.HIGH


def test_classify_unknown() -> None:
    rec = classify_failure("Something weird happened")
    assert rec.category == FailureCategory.UNKNOWN


def test_classify_critical_severity() -> None:
    rec = classify_failure("Fatal crash in core module")
    assert rec.severity == FailureSeverity.CRITICAL


def test_classify_low_severity() -> None:
    rec = classify_failure("Temporary retry due to warning")
    assert rec.severity == FailureSeverity.LOW


def test_signature_deterministic() -> None:
    r1 = classify_failure("Element not found: #btn", component="hand")
    r2 = classify_failure("Element not found: #btn", component="hand")
    assert r1.signature == r2.signature


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------


def _make_record(msg: str = "test error", trace_id: str = "t1") -> FailureRecord:
    return FailureRecord(
        category=FailureCategory.UI_ELEMENT,
        severity=FailureSeverity.MEDIUM,
        source=FailureSource.HAND,
        error_type="Error",
        error_message=msg,
        context=FailureContext(trace_id=trace_id, step_id="s1", step_index=0, capability="web.click"),
    )


def test_store_and_get() -> None:
    store = FailureStore()
    rec = _make_record()
    rec.compute_signature()
    fid = store.store(rec)
    assert store.get(fid) is rec


def test_store_index_by_category() -> None:
    store = FailureStore()
    rec = _make_record()
    rec.compute_signature()
    store.store(rec)
    assert len(store.get_by_category(FailureCategory.UI_ELEMENT)) == 1
    assert len(store.get_by_category(FailureCategory.NETWORK)) == 0


def test_store_index_by_signature() -> None:
    store = FailureStore()
    r1 = _make_record("Element not found")
    r1.compute_signature()
    r2 = _make_record("Element not found")
    r2.compute_signature()
    store.store(r1)
    store.store(r2)
    assert len(store.get_by_signature(r1.signature)) == 2


def test_store_get_recent() -> None:
    store = FailureStore()
    for i in range(5):
        r = _make_record(f"err {i}")
        r.compute_signature()
        store.store(r)
    assert len(store.get_recent(hours=1)) == 5


def test_store_count_by_signature() -> None:
    store = FailureStore()
    for _ in range(3):
        r = _make_record("same error")
        r.compute_signature()
        store.store(r)
    counts = store.count_by_signature(min_count=2)
    assert len(counts) >= 1
    assert counts[0][1] >= 3


# ---------------------------------------------------------------------------
# Clusterer
# ---------------------------------------------------------------------------


def test_clusterer_basic() -> None:
    store = FailureStore()
    _sm._store = store
    for _ in range(3):
        r = _make_record("click failed on button")
        r.compute_signature()
        store.store(r)

    clusterer = FailureClusterer()
    clusterer._store = store
    clusters = clusterer.cluster_recent(hours=1, min_size=2)
    assert len(clusters) >= 1
    assert clusters[0].failure_count >= 3


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------


def test_pattern_recurring() -> None:
    from datetime import UTC, datetime, timedelta

    store = FailureStore()
    _sm._store = store
    # Create 5 records with same signature spread over 2 hours
    for i in range(5):
        r = _make_record("element not visible")
        r.compute_signature()
        # Fake older timestamps
        r.timestamp = datetime.now(UTC) - timedelta(minutes=i * 30)
        store.store(r)

    clusterer = FailureClusterer()
    clusterer._store = store
    _cm._clusterer = clusterer

    detector = PatternDetector()
    detector._store = store
    detector._clusterer = clusterer
    patterns = detector.detect_patterns(hours=4)
    recurring = [p for p in patterns if p.pattern_type == PatternType.RECURRING]
    assert len(recurring) >= 1


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_analyzer_record_and_analyze() -> None:
    store = FailureStore()
    _sm._store = store
    _cm._clusterer = None  # will be recreated

    analyzer = FailureAnalyzer()
    analyzer._store = store

    for _ in range(3):
        await analyzer.record_failure("Element not found", component="hand", context={"trace_id": "t1", "step_id": "s1", "step_index": 0, "capability": "web.click"})

    report = await analyzer.analyze(hours=1)
    assert report.total_failures == 3
    assert report.health_score <= 1.0


@pytest.mark.asyncio
async def test_analyzer_empty() -> None:
    store = FailureStore()
    _sm._store = store
    _cm._clusterer = None

    analyzer = FailureAnalyzer()
    analyzer._store = store
    report = await analyzer.analyze(hours=1)
    assert report.total_failures == 0
    assert report.health_score == 1.0
