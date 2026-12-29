"""Lightweight JWT-compatible authentication helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any

from pydantic import BaseModel, Field

from aria.core.security.audit import get_security_audit_log


class AuthClaims(BaseModel):
    """Authentication claims used by ARIA APIs."""

    sub: str
    tenant_id: str = "default"
    roles: list[str] = Field(default_factory=lambda: ["user"])
    issued_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class JWTAuthService:
    """HS256 signed token service."""

    def __init__(self, secret: str | None = None) -> None:
        self._secret = (secret or os.getenv("ARIA_JWT_SECRET") or "change-me-in-production").encode(
            "utf-8",
        )
        self._audit = get_security_audit_log()

    def issue_token(
        self,
        subject: str,
        *,
        tenant_id: str = "default",
        roles: list[str] | None = None,
        ttl_minutes: int = 60,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Create one signed token."""
        now = datetime.now(UTC)
        claims = AuthClaims(
            sub=subject,
            tenant_id=tenant_id,
            roles=roles or ["user"],
            issued_at=now,
            expires_at=now + timedelta(minutes=max(1, ttl_minutes)),
            metadata=metadata or {},
        )
        token = self._encode(
            {
                "sub": claims.sub,
                "tenant_id": claims.tenant_id,
                "roles": claims.roles,
                "iat": int(claims.issued_at.timestamp()),
                "exp": int(claims.expires_at.timestamp()),
                "metadata": claims.metadata,
            },
        )
        self._audit.log("auth.token_issued", actor=subject, resource=tenant_id)
        return token

    def verify_token(self, token: str) -> AuthClaims:
        """Validate token signature and expiration."""
        payload = self._decode(token)
        now_ts = int(datetime.now(UTC).timestamp())
        exp = int(payload.get("exp", 0))
        if exp <= now_ts:
            self._audit.log("auth.token_rejected", outcome="expired")
            raise ValueError("Token expired")

        claims = AuthClaims(
            sub=str(payload.get("sub", "")),
            tenant_id=str(payload.get("tenant_id", "default")),
            roles=list(payload.get("roles", ["user"])),
            issued_at=datetime.fromtimestamp(int(payload.get("iat", now_ts)), tz=UTC),
            expires_at=datetime.fromtimestamp(exp, tz=UTC),
            metadata=dict(payload.get("metadata", {})),
        )
        self._audit.log("auth.token_validated", actor=claims.sub, resource=claims.tenant_id)
        return claims

    # ------------------------------------------------------------------
    # Internal token codec
    # ------------------------------------------------------------------

    def _encode(self, payload: dict[str, Any]) -> str:
        header = {"alg": "HS256", "typ": "JWT"}
        header_part = _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        payload_part = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        signing_input = f"{header_part}.{payload_part}".encode("utf-8")
        signature = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        signature_part = _b64url(signature)
        return f"{header_part}.{payload_part}.{signature_part}"

    def _decode(self, token: str) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token format")
        header_part, payload_part, signature_part = parts
        signing_input = f"{header_part}.{payload_part}".encode("utf-8")
        expected = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        actual = _b64url_decode(signature_part)
        if not hmac.compare_digest(expected, actual):
            self._audit.log("auth.token_rejected", outcome="signature_mismatch")
            raise ValueError("Invalid token signature")
        return json.loads(_b64url_decode(payload_part).decode("utf-8"))


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * ((4 - len(value) % 4) % 4)
    return base64.urlsafe_b64decode(value + padding)


_service: JWTAuthService | None = None


def get_jwt_auth_service() -> JWTAuthService:
    """Return singleton JWT auth service."""
    global _service  # noqa: PLW0603
    if _service is None:
        _service = JWTAuthService()
    return _service
