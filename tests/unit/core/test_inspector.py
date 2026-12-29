"""Tests for the Why NOT? Inspector."""

from __future__ import annotations

import pytest

import aria.core.trust.envelope as _te
import aria.inspector.inspector as _im
import aria.routing.records as _rs
import aria.routing.router as _rm

from aria.inspector.response import NotReason, ReasonType, Severity, Suggestion, WhyNotResponse
from aria.inspector.inspector import WhyNotInspector
from aria.routing.records import ActivationRecordStore, ToolActivationRecord


@pytest.fixture(autouse=True)
def _reset():
    _te._trust_envelope = None
    _im._inspector = None
    _rs._record_store = None
    _rm._router = None
    yield
    _te._trust_envelope = None
    _im._inspector = None
    _rs._record_store = None
    _rm._router = None


# ---------------------------------------------------------------------------
# NotReason
# ---------------------------------------------------------------------------


def test_not_reason_str() -> None:
    r = NotReason(reason_type=ReasonType.TRUST, message="low trust", component="trust")
    assert "[trust]" in str(r).lower()


# ---------------------------------------------------------------------------
# WhyNotResponse
# ---------------------------------------------------------------------------


def test_response_add_reason_sets_primary() -> None:
    resp = WhyNotResponse(action="web.click", status="NOT_EXECUTED")
    r1 = NotReason(reason_type=ReasonType.TRUST, severity=Severity.WARNING, message="w", component="t")
    resp.add_reason(r1)
    assert resp.primary_reason is r1


def test_response_primary_upgrades_on_higher_severity() -> None:
    resp = WhyNotResponse(action="web.click", status="NOT_EXECUTED")
    r1 = NotReason(reason_type=ReasonType.TRUST, severity=Severity.WARNING, message="w", component="t")
    r2 = NotReason(reason_type=ReasonType.SAFETY, severity=Severity.ERROR, message="e", component="s")
    resp.add_reason(r1)
    resp.add_reason(r2)
    assert resp.primary_reason is r2


def test_response_primary_does_not_downgrade() -> None:
    resp = WhyNotResponse(action="a", status="NOT_EXECUTED")
    r1 = NotReason(reason_type=ReasonType.SAFETY, severity=Severity.ERROR, message="e", component="s")
    r2 = NotReason(reason_type=ReasonType.TRUST, severity=Severity.INFO, message="i", component="t")
    resp.add_reason(r1)
    resp.add_reason(r2)
    assert resp.primary_reason is r1


def test_generate_summary_single() -> None:
    resp = WhyNotResponse(action="web.click", status="NOT_EXECUTED")
    resp.add_reason(NotReason(reason_type=ReasonType.TRUST, message="blocked", component="t"))
    s = resp.generate_summary()
    assert "web.click" in s
    assert "blocked" in s


def test_generate_summary_multiple() -> None:
    resp = WhyNotResponse(action="job.apply", status="NOT_EXECUTED")
    resp.add_reason(NotReason(reason_type=ReasonType.TRUST, message="low", component="t"))
    resp.add_reason(NotReason(reason_type=ReasonType.SAFETY, message="blocked", component="s"))
    s = resp.generate_summary()
    assert "2 reasons" in s


def test_generate_summary_empty() -> None:
    resp = WhyNotResponse(action="x", status="NOT_EXECUTED")
    s = resp.generate_summary()
    assert "no specific reasons" in s


def test_to_display_dict() -> None:
    resp = WhyNotResponse(action="web.fill", status="NOT_EXECUTED")
    resp.add_reason(NotReason(reason_type=ReasonType.UIREF, severity=Severity.WARNING, message="not found", component="uiref"))
    resp.add_suggestion(Suggestion(action="refresh", description="Refresh"))
    d = resp.to_display_dict()
    assert d["action"] == "web.fill"
    assert d["reason_count"] == 1
    assert len(d["all_reasons"]) == 1
    assert len(d["suggestions"]) == 1


# ---------------------------------------------------------------------------
# Suggestion
# ---------------------------------------------------------------------------


def test_suggestions_sorted_by_priority() -> None:
    resp = WhyNotResponse(action="a", status="NOT_EXECUTED")
    resp.add_suggestion(Suggestion(action="b", description="low", priority=3))
    resp.add_suggestion(Suggestion(action="a", description="high", priority=1))
    assert resp.suggestions[0].priority == 1


# ---------------------------------------------------------------------------
# WhyNotInspector
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_inspector_collects_trust_blocked() -> None:
    from aria.core.trust.envelope import TrustLevel

    inspector = WhyNotInspector()
    inspector._trust_envelope._state.level = TrustLevel.LOW

    resp = await inspector.inspect("web.fill")
    # LOW trust blocks web.fill
    trust_reasons = [r for r in resp.reasons if r.reason_type == ReasonType.TRUST]
    assert len(trust_reasons) >= 1
    assert any("blocked" in r.message.lower() for r in trust_reasons)


@pytest.mark.asyncio
async def test_inspector_collects_trust_requires_human() -> None:
    inspector = WhyNotInspector()
    # MEDIUM trust requires human for irreversible actions
    resp = await inspector.inspect("job.apply")
    trust_reasons = [r for r in resp.reasons if r.reason_type == ReasonType.TRUST]
    assert any("human" in r.message.lower() for r in trust_reasons)


@pytest.mark.asyncio
async def test_inspector_collects_safety_reasons() -> None:
    inspector = WhyNotInspector()
    resp = await inspector.inspect("payment.submit")
    safety_reasons = [r for r in resp.reasons if r.reason_type == ReasonType.SAFETY]
    assert len(safety_reasons) >= 1


@pytest.mark.asyncio
async def test_inspector_generates_suggestions() -> None:
    from aria.core.trust.envelope import TrustLevel

    inspector = WhyNotInspector()
    inspector._trust_envelope._state.level = TrustLevel.LOW
    resp = await inspector.inspect("web.fill")
    assert len(resp.suggestions) >= 1


@pytest.mark.asyncio
async def test_inspector_inspect_trace_empty() -> None:
    inspector = WhyNotInspector()
    results = await inspector.inspect_trace("nonexistent-trace")
    assert results == []


@pytest.mark.asyncio
async def test_inspector_inspect_trace_with_records() -> None:
    import datetime as _dt

    store = ActivationRecordStore()
    rec = ToolActivationRecord(
        decision_id="d1",
        timestamp=_dt.datetime.now(_dt.timezone.utc),
        intent_id="i1",
        intent_type="observe",
        intent_goal="web.click",
        selected_tool=None,  # no tool selected = blocked
        trace_id="t1",
        rejections={"hand": [{"constraint_type": "TRUST_LEVEL", "message": "Trust LOW"}]},
    )
    await store.store(rec)

    inspector = WhyNotInspector()
    inspector._record_store = store
    results = await inspector.inspect_trace("t1")
    assert len(results) == 1
    assert results[0].action == "web.click"


@pytest.mark.asyncio
async def test_inspector_etac_reasons_collected() -> None:
    import datetime as _dt

    store = ActivationRecordStore()
    rec = ToolActivationRecord(
        decision_id="d2",
        timestamp=_dt.datetime.now(_dt.timezone.utc),
        intent_id="i2",
        intent_type="interact",
        intent_goal="hand.click",
        selected_tool="eye",
        trace_id="t2",
        rejections={"hand": [{"constraint_type": "UI_UNKNOWN", "message": "No UI knowledge", "details": {}}]},
    )
    await store.store(rec)

    inspector = WhyNotInspector()
    inspector._record_store = store
    resp = await inspector.inspect("hand.click", trace_id="t2")
    etac_reasons = [r for r in resp.reasons if r.component == "etac"]
    assert len(etac_reasons) >= 1
