"""Dynamic secrets management for runtime credentials."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from enum import Enum
import os
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.security.audit import get_security_audit_log
from aria.core.security.encryption import get_encryption_service
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SecretState(str, Enum):
    """Lifecycle states for secrets."""

    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"
    WIPED = "wiped"


class SecretRecord(BaseModel):
    """Stored metadata for one secret."""

    secret_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    value_encrypted: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    rotated_at: datetime | None = None
    last_used_at: datetime | None = None
    state: SecretState = SecretState.ACTIVE
    tags: dict[str, Any] = Field(default_factory=dict)

    def is_active(self) -> bool:
        """Return True when secret can be used."""
        if self.state != SecretState.ACTIVE:
            return False
        if self.expires_at and self.expires_at <= datetime.now(UTC):
            return False
        return True


class SecretsManager:
    """Runtime secrets manager with TTL, revocation, and rotation."""

    def __init__(self, path: str = "data/security/secrets.json") -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._encryption = get_encryption_service()
        self._audit = get_security_audit_log()
        self._records: dict[str, SecretRecord] = {}
        self._name_index: dict[str, str] = {}
        self._load()

    # ------------------------------------------------------------------
    # Lifecycle operations
    # ------------------------------------------------------------------

    def create_secret(
        self,
        name: str,
        value: str,
        *,
        ttl_seconds: int | None = None,
        tags: dict[str, Any] | None = None,
    ) -> SecretRecord:
        """Create new secret record."""
        expires_at = None
        if ttl_seconds is not None and ttl_seconds > 0:
            expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)

        encrypted = self._encryption.encrypt(value)
        record = SecretRecord(
            name=name,
            value_encrypted=encrypted,
            expires_at=expires_at,
            tags=tags or {},
        )
        self._records[record.secret_id] = record
        self._name_index[name] = record.secret_id
        self._save()
        self._audit.log("secrets.created", resource=name)
        return record.model_copy(deep=True)

    def get_secret_value(self, name_or_id: str) -> str | None:
        """Return decrypted secret value if active."""
        record = self._resolve(name_or_id)
        if record is None:
            return None
        if record.expires_at and record.expires_at <= datetime.now(UTC):
            record.state = SecretState.EXPIRED
            self._save()
            self._audit.log("secrets.expired", resource=record.name, outcome="expired")
            return None
        if record.state != SecretState.ACTIVE:
            return None

        record.last_used_at = datetime.now(UTC)
        self._save()
        self._audit.log("secrets.accessed", resource=record.name)
        return self._encryption.decrypt(record.value_encrypted)

    def revoke_secret(self, name_or_id: str, *, reason: str = "manual") -> bool:
        """Immediately revoke one secret."""
        record = self._resolve(name_or_id)
        if record is None:
            return False
        record.state = SecretState.REVOKED
        self._save()
        self._audit.log("secrets.revoked", resource=record.name, outcome=reason)
        return True

    def rotate_secret(
        self,
        name_or_id: str,
        new_value: str,
        *,
        ttl_seconds: int | None = None,
    ) -> SecretRecord | None:
        """Rotate value for existing secret."""
        record = self._resolve(name_or_id)
        if record is None:
            return None
        record.value_encrypted = self._encryption.encrypt(new_value)
        record.rotated_at = datetime.now(UTC)
        record.state = SecretState.ACTIVE
        if ttl_seconds is not None and ttl_seconds > 0:
            record.expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        self._save()
        self._audit.log("secrets.rotated", resource=record.name)
        return record.model_copy(deep=True)

    def wipe_secret(self, name_or_id: str) -> bool:
        """Irreversibly remove secret content."""
        record = self._resolve(name_or_id)
        if record is None:
            return False
        record.value_encrypted = ""
        record.state = SecretState.WIPED
        self._save()
        self._audit.log("secrets.wiped", resource=record.name)
        return True

    def revoke_all(self, *, reason: str = "global") -> int:
        """Revoke all active secrets."""
        count = 0
        for record in self._records.values():
            if record.state == SecretState.ACTIVE:
                record.state = SecretState.REVOKED
                count += 1
        if count:
            self._save()
        self._audit.log("secrets.revoke_all", outcome=reason, details={"count": count})
        return count

    def expire_overdue(self) -> int:
        """Expire secrets that crossed TTL."""
        count = 0
        now = datetime.now(UTC)
        for record in self._records.values():
            if (
                record.state == SecretState.ACTIVE
                and record.expires_at is not None
                and record.expires_at <= now
            ):
                record.state = SecretState.EXPIRED
                count += 1
        if count:
            self._save()
        return count

    def leak_suspected(self, details: dict[str, Any] | None = None) -> int:
        """Emergency response: global revoke + audit event."""
        revoked = self.revoke_all(reason="leak_suspected")
        self._audit.log(
            "secrets.leak_suspected",
            outcome="critical",
            details=details or {},
        )
        return revoked

    def list_metadata(self) -> list[SecretRecord]:
        """List metadata without revealing clear-text values."""
        return [record.model_copy(deep=True) for record in self._records.values()]

    # ------------------------------------------------------------------
    # Persistence internals
    # ------------------------------------------------------------------

    def _resolve(self, name_or_id: str) -> SecretRecord | None:
        record = self._records.get(name_or_id)
        if record is not None:
            return record
        secret_id = self._name_index.get(name_or_id)
        if secret_id is None:
            return None
        return self._records.get(secret_id)

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                return
            for item in payload:
                record = SecretRecord.model_validate(item)
                self._records[record.secret_id] = record
                self._name_index[record.name] = record.secret_id
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load secrets store", error=str(exc))

    def _save(self) -> None:
        payload = [record.model_dump(mode="json") for record in self._records.values()]
        self._path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


class SecretProvider(Protocol):
    """Provider interface for retrieving integration secrets."""

    def get_secret(self, key: str) -> str | None:
        """Return secret value when available."""


class EnvironmentSecretProvider:
    """Resolve secrets from environment variables."""

    def get_secret(self, key: str) -> str | None:
        value = os.getenv(key)
        return value if value else None


class SecretManagerProvider:
    """Resolve secrets via managed encrypted secrets store."""

    def __init__(self, manager: SecretsManager | None = None) -> None:
        self._manager = manager or get_secrets_manager()

    def get_secret(self, key: str) -> str | None:
        return self._manager.get_secret_value(key)


def get_secret_provider(*, prefer_env: bool = True) -> SecretProvider:
    """Return default pluggable secret provider."""

    if prefer_env:
        return EnvironmentSecretProvider()
    return SecretManagerProvider()


_manager: SecretsManager | None = None


def get_secrets_manager() -> SecretsManager:
    """Return singleton secrets manager."""
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = SecretsManager()
    return _manager
