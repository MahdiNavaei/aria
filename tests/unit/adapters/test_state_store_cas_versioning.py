from __future__ import annotations

import asyncio

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.asyncio
async def test_apply_transition_cas_rejects_version_mismatch() -> None:
    store = InMemoryStateStore()
    key = "hitl:version-mismatch"
    await store.set_session_state(
        key,
        {
            "status": "pending",
            "decision_state": "waiting",
            "version": 2,
        },
    )

    result = await store.apply_transition_cas(
        key,
        expected_state="pending",
        expected_version=1,
        transition_id="cas:version-mismatch",
        mutation={"status": "expired"},
    )
    assert result.applied is False
    assert result.reason == "version_mismatch"


@pytest.mark.asyncio
async def test_apply_transition_cas_concurrent_single_apply() -> None:
    store = InMemoryStateStore()
    key = "hitl:cas-concurrent"
    await store.set_session_state(
        key,
        {
            "status": "pending",
            "decision_state": "waiting",
            "version": 0,
        },
    )

    first, second = await asyncio.gather(
        store.apply_transition_cas(
            key,
            expected_state="pending",
            expected_version=0,
            transition_id="cas:1",
            mutation={"status": "expired"},
        ),
        store.apply_transition_cas(
            key,
            expected_state="pending",
            expected_version=0,
            transition_id="cas:2",
            mutation={"status": "expired"},
        ),
    )
    applied = sorted([first.applied, second.applied])
    assert applied == [False, True]
