from __future__ import annotations

import pytest

import aria.core.reliability.effect_ledger as effect_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.effect_ledger import (
    ActionSafetyClass,
    EffectLedger,
    compute_effect_fingerprint,
)


def test_effect_fingerprint_is_deterministic() -> None:
    fp_a = compute_effect_fingerprint(
        adapter_id="hand:web",
        action_type="web.click",
        target_resource_id="https://example.com/path",
        normalized_payload_digest="abc123",
    )
    fp_b = compute_effect_fingerprint(
        adapter_id="hand:web",
        action_type="web.click",
        target_resource_id="https://example.com/path",
        normalized_payload_digest="abc123",
    )
    fp_c = compute_effect_fingerprint(
        adapter_id="hand:web",
        action_type="web.click",
        target_resource_id="https://example.com/other",
        normalized_payload_digest="abc123",
    )
    assert fp_a == fp_b
    assert fp_a != fp_c


@pytest.mark.asyncio
async def test_irreversible_requires_idempotency_key(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(effect_module, "get_state_store", _store)
    ledger = EffectLedger(ttl_seconds=600)
    reservation = await ledger.prepare(
        tenant_id="tenant-a",
        idempotency_key="",
        adapter_id="hand:web",
        action_type="web.click",
        action_class=ActionSafetyClass.IRREVERSIBLE_WRITE,
        parameters={"url": "https://example.com"},
    )
    assert reservation.allowed is False
    assert reservation.reason == "missing_idempotency_key"


@pytest.mark.asyncio
async def test_irreversible_duplicate_returns_already_applied(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(effect_module, "get_state_store", _store)
    ledger = EffectLedger(ttl_seconds=600)
    first = await ledger.prepare(
        tenant_id="tenant-a",
        idempotency_key="idmp-1",
        adapter_id="hand:web",
        action_type="web.click",
        action_class=ActionSafetyClass.IRREVERSIBLE_WRITE,
        parameters={"url": "https://example.com"},
    )
    assert first.allowed is True
    assert first.already_applied is False
    applied = await ledger.finalize(
        ledger_key=first.key,
        owner=first.owner,
        observed_effect_fingerprint=first.planned_effect_fingerprint,
        result_payload={"status": "ok"},
    )
    assert applied is True

    second = await ledger.prepare(
        tenant_id="tenant-a",
        idempotency_key="idmp-1",
        adapter_id="hand:web",
        action_type="web.click",
        action_class=ActionSafetyClass.IRREVERSIBLE_WRITE,
        parameters={"url": "https://example.com"},
    )
    assert second.allowed is True
    assert second.already_applied is True
    assert second.reason == "already_applied"
    assert second.observed_effect_fingerprint


@pytest.mark.asyncio
async def test_release_planned_reservation_reopens_key(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(effect_module, "get_state_store", _store)
    ledger = EffectLedger(ttl_seconds=600)
    first = await ledger.prepare(
        tenant_id="tenant-a",
        idempotency_key="idmp-release-1",
        adapter_id="hand:web",
        action_type="web.navigate",
        action_class=ActionSafetyClass.SAFE_WRITE_REVERSIBLE,
        parameters={"url": "https://example.com"},
    )
    assert first.allowed is True

    released = await ledger.release(
        ledger_key=first.key,
        owner=first.owner,
    )
    assert released is True

    second = await ledger.prepare(
        tenant_id="tenant-a",
        idempotency_key="idmp-release-1",
        adapter_id="hand:web",
        action_type="web.navigate",
        action_class=ActionSafetyClass.SAFE_WRITE_REVERSIBLE,
        parameters={"url": "https://example.com"},
    )
    assert second.allowed is True
    assert second.reason == "planned"
