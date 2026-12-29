"""Scoped synthetic authentication for local Phase 9/10 ASGI drills."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import secrets
from typing import Any

from fastapi.testclient import TestClient

from aria.config import get_settings


@contextmanager
def authenticated_local_client(app: Any, *, admin: bool) -> Iterator[TestClient]:
    """Use an ephemeral in-process API key for a local TestClient run only."""
    settings = get_settings()
    auth = settings.api.auth
    previous_tokens = dict(auth.tokens)
    previous_admins = list(auth.admin_principals)
    principal = "aria_phase10_validation"
    token = secrets.token_urlsafe(32)
    auth.tokens = {principal: token}
    auth.admin_principals = [principal] if admin else []

    try:
        with TestClient(app) as client:
            client.headers.update({"x-api-key": token})
            yield client
    finally:
        auth.tokens = previous_tokens
        auth.admin_principals = previous_admins
