"""Authenticated local ASGI clients for Phase 9 permission tests."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app
from aria.adapters.redis import state_store
from aria.config import get_settings


@pytest.fixture
def phase9_client(monkeypatch: pytest.MonkeyPatch):
    """Use ephemeral keys and exercise real API principal/admin dependencies."""
    user_key = secrets.token_urlsafe(32)
    admin_key = secrets.token_urlsafe(32)
    other_key = secrets.token_urlsafe(32)
    auth = get_settings().api.auth
    monkeypatch.setattr(auth, "tokens", {
        "phase9-e2e-user": user_key,
        "phase9-e2e-admin": admin_key,
        "phase9-e2e-other": other_key,
    })
    monkeypatch.setattr(auth, "admin_principals", ["phase9-e2e-admin"])
    # TestClient creates a new event loop for each fixture. Do not reuse a
    # Redis client already bound to another test's loop.
    monkeypatch.setattr(state_store, "_state_store", None)
    with TestClient(app) as client:
        try:
            yield client, {"x-api-key": user_key}, {"x-api-key": admin_key}, {"x-api-key": other_key}
        finally:
            async def close_fixture_store() -> None:
                store = state_store._state_store
                if store is not None:
                    await store.disconnect()
                    state_store._state_store = None

            client.portal.call(close_fixture_store)
