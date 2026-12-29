"""Encryption-at-rest helper for sensitive payloads."""

from __future__ import annotations

import base64
import hashlib
import os
from itertools import cycle

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class EncryptionService:
    """Encrypt/decrypt secrets with optional Fernet backend."""

    def __init__(self, key_material: str | None = None) -> None:
        self._key_material = (
            key_material
            or os.getenv("ARIA_ENCRYPTION_KEY")
            or os.getenv("ARIA_JWT_SECRET")
            or "local-dev-insecure-key"
        )
        self._fernet = self._init_fernet()

    def encrypt(self, plain_text: str) -> str:
        """Encrypt text and return opaque token."""
        data = plain_text.encode("utf-8")
        if self._fernet is not None:
            return self._fernet.encrypt(data).decode("utf-8")
        return self._xor_encrypt(data)

    def decrypt(self, cipher_text: str) -> str:
        """Decrypt opaque token and return clear text."""
        if self._fernet is not None:
            return self._fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
        return self._xor_decrypt(cipher_text).decode("utf-8")

    def _init_fernet(self):  # noqa: ANN202
        try:
            from cryptography.fernet import Fernet  # type: ignore[import-untyped]
        except Exception:
            logger.warning(
                "cryptography package unavailable, using fallback obfuscation",
            )
            return None

        digest = hashlib.sha256(self._key_material.encode("utf-8")).digest()
        key = base64.urlsafe_b64encode(digest)
        return Fernet(key)

    def _xor_encrypt(self, data: bytes) -> str:
        key = hashlib.sha256(self._key_material.encode("utf-8")).digest()
        encoded = bytes(a ^ b for a, b in zip(data, cycle(key)))
        return base64.urlsafe_b64encode(encoded).decode("utf-8")

    def _xor_decrypt(self, token: str) -> bytes:
        key = hashlib.sha256(self._key_material.encode("utf-8")).digest()
        data = base64.urlsafe_b64decode(token.encode("utf-8"))
        return bytes(a ^ b for a, b in zip(data, cycle(key)))


_service: EncryptionService | None = None


def get_encryption_service() -> EncryptionService:
    """Return singleton encryption service."""
    global _service  # noqa: PLW0603
    if _service is None:
        _service = EncryptionService()
    return _service
