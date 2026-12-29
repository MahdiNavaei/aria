"""Tests for the failure record schema."""

from __future__ import annotations

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureCluster,
    FailureContext,
    FailureRecord,
    FailureSeverity,
    FailureSource,
    FailureTaxonomy,
)


def _make_failure(
    error_msg: str = "Element not found",
    category: FailureCategory = FailureCategory.UI_ELEMENT,
    capability: str = "web.click",
    trace_id: str = "trace-1",
) -> FailureRecord:
    return FailureRecord(
        category=category,
        severity=FailureSeverity.MEDIUM,
        source=FailureSource.HAND,
        error_type="ElementNotFoundError",
        error_message=error_msg,
        context=FailureContext(
            trace_id=trace_id,
            step_id="step-1",
            step_index=0,
            capability=capability,
        ),
    )


# ---------------------------------------------------------------------------
# FailureRecord
# ---------------------------------------------------------------------------


def test_failure_record_compute_signature() -> None:
    f = _make_failure()
    sig = f.compute_signature()
    assert sig is not None
    assert len(sig) == 16
    assert f.signature == sig


def test_signature_deterministic() -> None:
    f1 = _make_failure("Element 123 not found")
    f2 = _make_failure("Element 456 not found")
    # Numbers replaced with N -> same signature
    assert f1.compute_signature() == f2.compute_signature()


def test_signature_different_for_different_categories() -> None:
    f1 = _make_failure(category=FailureCategory.UI_ELEMENT)
    f2 = _make_failure(category=FailureCategory.NETWORK)
    assert f1.compute_signature() != f2.compute_signature()


# ---------------------------------------------------------------------------
# FailureCluster
# ---------------------------------------------------------------------------


def test_cluster_add_failure() -> None:
    f = _make_failure()
    f.compute_signature()
    cluster = FailureCluster(
        signature=f.signature or "",
        category=f.category,
        source=f.source,
        representative_failure_id=f.failure_id,
        representative_message=f.error_message,
        first_seen=f.timestamp,
        last_seen=f.timestamp,
        failure_count=1,
    )
    f2 = _make_failure(trace_id="trace-2")
    cluster.add_failure(f2)
    assert cluster.failure_count == 2
    assert "trace-2" in cluster.affected_traces


# ---------------------------------------------------------------------------
# FailureTaxonomy
# ---------------------------------------------------------------------------


def test_taxonomy_auto_cluster() -> None:
    taxonomy = FailureTaxonomy()
    f1 = _make_failure("Element 1 not found", trace_id="t1")
    f2 = _make_failure("Element 2 not found", trace_id="t2")
    f3 = _make_failure("Element 3 not found", trace_id="t3")

    c1 = taxonomy.add_failure(f1)
    c2 = taxonomy.add_failure(f2)
    c3 = taxonomy.add_failure(f3)

    # All should be in the same cluster (same signature)
    assert c1.cluster_id == c2.cluster_id == c3.cluster_id
    assert taxonomy.total_failures == 3
    assert taxonomy.cluster_count == 1
    assert c3.failure_count == 3


def test_taxonomy_separate_clusters() -> None:
    taxonomy = FailureTaxonomy()
    f1 = _make_failure("Element not found", category=FailureCategory.UI_ELEMENT)
    f2 = _make_failure("Connection refused", category=FailureCategory.NETWORK)
    taxonomy.add_failure(f1)
    taxonomy.add_failure(f2)
    assert taxonomy.cluster_count == 2


def test_taxonomy_get_top_clusters() -> None:
    taxonomy = FailureTaxonomy()
    for i in range(5):
        taxonomy.add_failure(_make_failure(f"Error {i}", trace_id=f"t{i}"))
    for i in range(2):
        taxonomy.add_failure(
            _make_failure(
                "Timeout", category=FailureCategory.TIMEOUT, trace_id=f"t-timeout-{i}",
            ),
        )
    top = taxonomy.get_top_clusters(limit=5)
    assert len(top) == 2
    assert top[0].failure_count >= top[1].failure_count


def test_taxonomy_get_unresolved() -> None:
    taxonomy = FailureTaxonomy()
    taxonomy.add_failure(_make_failure())
    unresolved = taxonomy.get_unresolved()
    assert len(unresolved) == 1
    assert unresolved[0].is_resolved is False


def test_taxonomy_filter_by_category() -> None:
    taxonomy = FailureTaxonomy()
    taxonomy.add_failure(_make_failure(category=FailureCategory.UI_ELEMENT))
    taxonomy.add_failure(_make_failure("net err", category=FailureCategory.NETWORK))
    ui_clusters = taxonomy.get_top_clusters(category=FailureCategory.UI_ELEMENT)
    assert all(c.category == FailureCategory.UI_ELEMENT for c in ui_clusters)
