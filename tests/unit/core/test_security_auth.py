from __future__ import annotations

import pytest

from aria.core.security.auth import JWTAuthService


def test_jwt_issue_and_verify() -> None:
    service = JWTAuthService(secret="test-secret")
    token = service.issue_token("user-1", tenant_id="tenant-a", roles=["admin"], ttl_minutes=10)
    claims = service.verify_token(token)
    assert claims.sub == "user-1"
    assert claims.tenant_id == "tenant-a"
    assert "admin" in claims.roles


def test_jwt_rejects_tampered_token() -> None:
    service = JWTAuthService(secret="test-secret")
    token = service.issue_token("user-1")
    tampered = token + "abc"
    with pytest.raises(ValueError):
        service.verify_token(tampered)
