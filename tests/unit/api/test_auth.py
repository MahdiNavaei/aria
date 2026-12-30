"""Regression tests for principal authentication and ownership boundaries."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from aria.api.auth import (
    authenticate_api_token,
    extract_api_token,
    hitl_approval_binding_valid,
    Principal,
    require_admin_principal,
    principal_owns_resource,
    require_principal,
    websocket_response_subprotocol,
)
from aria.api.task_history import read_task_history_state, record_task_history_state
from aria.api.routes.hitl import _pending_sessions_for_owner

_ALICE_KEY = "alice-test-key-" + ("a" * 40)
_BOB_KEY = "bob-test-key-" + ("b" * 40)


def _request(token: str | None = None, *, path_params: dict[str, str] | None = None) -> Request:
    headers: list[tuple[bytes, bytes]] = []
    if token is not None:
        headers.append((b"x-api-key", token.encode("utf-8")))
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/tasks",
            "raw_path": b"/api/tasks",
            "query_string": b"",
            "headers": headers,
            "client": ("127.0.0.1", 1234),
            "server": ("127.0.0.1", 8000),
            "path_params": path_params or {},
        },
    )


def test_api_keys_resolve_distinct_principals_and_reject_missing_credentials() -> None:
    token_subjects = {"alice": _ALICE_KEY, "bob": _BOB_KEY}

    assert authenticate_api_token(_ALICE_KEY, token_subjects).user_id == "alice"  # type: ignore[union-attr]
    assert authenticate_api_token(_BOB_KEY, token_subjects).user_id == "bob"  # type: ignore[union-attr]
    assert authenticate_api_token(None, token_subjects) is None
    assert authenticate_api_token("unknown-key", token_subjects) is None


@pytest.mark.asyncio
async def test_http_principal_is_required_and_cross_owner_task_is_hidden(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import aria.adapters.redis as redis_adapter
    import aria.config as config_module

    monkeypatch.setattr(
        config_module,
        "get_settings",
        lambda: SimpleNamespace(
            api=SimpleNamespace(auth=SimpleNamespace(tokens={"alice": _ALICE_KEY, "bob": _BOB_KEY})),
        ),
    )

    with pytest.raises(HTTPException) as missing:
        await require_principal(_request())
    assert missing.value.status_code == 401

    class FakeStore:
        async def get_session_state(self, task_id: str) -> dict[str, str] | None:
            return {"owner_id": "alice"} if task_id == "alice-task" else None

    async def get_store() -> FakeStore:
        return FakeStore()

    monkeypatch.setattr(redis_adapter, "get_state_store", get_store)

    alice = await require_principal(_request(_ALICE_KEY, path_params={"task_id": "alice-task"}))
    assert alice.user_id == "alice"

    with pytest.raises(HTTPException) as denied:
        await require_principal(_request(_BOB_KEY, path_params={"task_id": "alice-task"}))
    assert denied.value.status_code == 404
    assert principal_owns_resource("alice", "alice")
    assert not principal_owns_resource("bob", "alice")


def test_high_risk_approval_requires_matching_pending_request_id() -> None:
    assert hitl_approval_binding_valid("approve", "request-1", "request-1", "pending")
    assert not hitl_approval_binding_valid("approve", None, "request-1", "pending")
    assert not hitl_approval_binding_valid("approve", "request-2", "request-1", "pending")
    assert not hitl_approval_binding_valid("approve", "request-1", "request-1", "resolved")
    assert hitl_approval_binding_valid("reject", None, "request-1", "pending")

@pytest.mark.asyncio
async def test_task_history_is_partitioned_between_principals() -> None:
    class FakeStore:
        def __init__(self) -> None:
            self.values: dict[str, dict[str, object]] = {}

        async def get_session_state(self, key: str) -> dict[str, object] | None:
            return self.values.get(key)

        async def set_session_state(self, key: str, value: dict[str, object]) -> None:
            self.values[key] = value

    store = FakeStore()
    await record_task_history_state(
        store,
        "task-a",
        {"goal": "private A", "owner_id": "alice"},
    )
    await record_task_history_state(
        store,
        "task-b",
        {"goal": "private B", "owner_id": "bob"},
    )

    alice_history = await read_task_history_state(store, owner_id="alice")
    bob_history = await read_task_history_state(store, owner_id="bob")
    assert [item["task_id"] for item in alice_history] == ["task-a"]
    assert [item["task_id"] for item in bob_history] == ["task-b"]

@pytest.mark.asyncio
async def test_pending_hitl_sessions_are_filtered_by_owner() -> None:
    class FakeStore:
        async def hitl_pending_smembers(self) -> set[str]:
            return {"task-a", "task-b"}

        async def get_session_state(self, session_id: str) -> dict[str, str] | None:
            owners = {"task-a": "alice", "task-b": "bob"}
            owner = owners.get(session_id)
            return {"owner_id": owner} if owner else None

    owned = await _pending_sessions_for_owner(FakeStore(), "alice")
    assert owned == ["task-a"]

def test_websocket_token_delivery_uses_header_or_auth_subprotocol_only() -> None:
    token = "local-owner-key-" + ("k" * 32)
    assert extract_api_token(api_key_header=token, subprotocols=["aria-auth.other"]) == token
    assert extract_api_token(authorization_header=f"Bearer {token}") == token
    assert extract_api_token(subprotocols=[f"aria-auth.{token}"]) == token
    assert extract_api_token(subprotocols=["unknown-protocol"]) == ""

@pytest.mark.asyncio
async def test_global_admin_permission_is_explicit_and_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import aria.config as config_module

    monkeypatch.setattr(
        config_module,
        "get_settings",
        lambda: SimpleNamespace(
            api=SimpleNamespace(
                auth=SimpleNamespace(admin_principals=["owner"]),
            ),
        ),
    )

    owner = _request()
    owner.state.principal = Principal("owner")
    assert (await require_admin_principal(owner)).user_id == "owner"
    from aria.api.routes.auth import current_principal

    assert await current_principal(Principal("owner")) == {"user_id": "owner", "is_admin": True}
    assert await current_principal(Principal("alice")) == {"user_id": "alice", "is_admin": False}

    member = _request()
    member.state.principal = Principal("alice")
    with pytest.raises(HTTPException) as denied:
        await require_admin_principal(member)
    assert denied.value.status_code == 403

    unauthenticated = _request()
    with pytest.raises(HTTPException) as missing:
        await require_admin_principal(unauthenticated)
    assert missing.value.status_code == 401


def test_websocket_server_selects_only_neutral_offered_protocol() -> None:
    assert websocket_response_subprotocol(["aria-v1", "aria-auth.secret"]) == "aria-v1"
    assert websocket_response_subprotocol(["aria-auth.secret"]) is None
    assert websocket_response_subprotocol([]) is None
