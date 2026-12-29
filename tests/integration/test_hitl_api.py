"""Integration tests for HITL API."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app

client = TestClient(app)


def test_hitl_pending_count() -> None:
    """GET /api/hitl/pending_count returns count."""
    response = client.get("/api/hitl/pending_count")
    assert response.status_code == 200
    body = response.json()
    assert "count" in body
    assert isinstance(body["count"], int)
    assert body["count"] >= 0


def test_hitl_latest_pending() -> None:
    """GET /api/hitl/latest_pending returns pending or null."""
    response = client.get("/api/hitl/latest_pending")
    assert response.status_code == 200
    body = response.json()
    assert "pending" in body
    if body["pending"] is not None:
        assert "request_id" in body["pending"]
        assert "reason" in body["pending"]
        assert "task_id" in body["pending"]
