"""Signing and verification helpers for learning artifacts."""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path

from aria.config import get_settings


def canonical_digest(payload: str) -> str:
    """Return deterministic SHA-256 hex digest for canonical payload."""

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sign_text(*, payload: str, secret: str) -> str:
    """Sign canonical text payload with HMAC-SHA256."""

    mac = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), digestmod=hashlib.sha256)
    return mac.hexdigest()


def verify_text(*, payload: str, secret: str, signature: str) -> bool:
    """Verify payload signature using constant-time comparison."""

    expected = sign_text(payload=payload, secret=secret)
    return hmac.compare_digest(expected, str(signature or "").strip())


def resolve_signing_context() -> tuple[bool, str, str]:
    """Resolve (enabled,key_ref,secret) from runtime config/environment."""

    cfg = get_settings().learning_artifacts.signing
    enabled = bool(cfg.enabled)
    key_ref = os.getenv(cfg.signing_key_ref_env, "").strip()
    secret = os.getenv(cfg.signing_secret_env, "").strip()
    return enabled, key_ref, secret


def sign_file(path: Path, *, key_ref: str, secret: str) -> str:
    """Sign file content and return signature digest."""

    payload = path.read_text(encoding="utf-8")
    return sign_text(payload=payload, secret=secret)


def verify_file(path: Path, *, secret: str, signature: str) -> bool:
    """Verify signature for one artifact file."""

    payload = path.read_text(encoding="utf-8")
    return verify_text(payload=payload, secret=secret, signature=signature)

