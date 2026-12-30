"""
Context Storage for ARIA.

Stores user context in local JSON files with thread-safe operations.
"""

from __future__ import annotations

import json
from json import JSONDecodeError
import logging
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aria.core.user_context.schema import (
    InteractionRecord,
    UserIdentity,
    UserPreferences,
    UserProfile,
)

from aria.utils.storage_paths import bounded_storage_path, storage_component

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class ContextStorage:
    """Local file storage for user context."""

    def __init__(self, base_path: str | None = None) -> None:
        if base_path:
            self.base_path = Path(base_path)
        else:
            try:
                from aria.config.settings import get_settings
                self.base_path = Path(get_settings().user_context.storage_path)
            except Exception:
                self.base_path = Path("data")

        self.base_path = self.base_path.resolve(strict=False)
        self.identities_path = self.checked_path("identities")
        self.profiles_path = self.checked_path("profiles")
        self.preferences_path = self.checked_path("preferences")
        self.history_path = self.checked_path("history")

        for p in [self.identities_path, self.profiles_path, self.preferences_path, self.history_path]:
            p.mkdir(parents=True, exist_ok=True)

        self._locks: dict[str, threading.Lock] = {}

    def checked_path(self, *components: str) -> Path:
        return bounded_storage_path(self.base_path, *components)

    def _checked_file(self, path: Path) -> Path:
        return self.checked_path(*path.relative_to(self.base_path).parts)

    def _get_lock(self, key: str) -> threading.Lock:
        if key not in self._locks:
            self._locks[key] = threading.Lock()
        return self._locks[key]

    def _read_json(self, path: Path) -> dict | None:
        path = self._checked_file(path)
        if not path.exists():
            return None
        with self._get_lock(str(path)):
            try:
                with path.open("r", encoding="utf-8") as f:
                    payload = json.load(f)
            except (OSError, JSONDecodeError) as exc:
                logger.warning("Failed to load user-context JSON (%s): %s", path, exc)
                return None
            if not isinstance(payload, dict):
                logger.warning(
                    "Ignoring non-object user-context JSON payload (%s): %s",
                    path,
                    type(payload).__name__,
                )
                return None
            return payload

    def _write_json(self, path: Path, data: dict) -> None:
        path = self._checked_file(path)
        with self._get_lock(str(path)):
            with path.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)

    # ===== Identity =====

    async def load_identity(self, user_id: str) -> UserIdentity | None:
        data = self._read_json(self.checked_path("identities", f"{storage_component(user_id)}.json"))
        return UserIdentity.model_validate(data) if data and data.get("user_id") == user_id else None

    async def save_identity(self, identity: UserIdentity) -> None:
        self._write_json(self.checked_path("identities", f"{storage_component(identity.user_id)}.json"), identity.model_dump(mode="json"))

    # ===== Profile =====

    async def load_profile(self, user_id: str) -> UserProfile | None:
        data = self._read_json(self.checked_path("profiles", f"{storage_component(user_id)}.json"))
        return UserProfile.model_validate(data) if data and data.get("user_id") == user_id else None

    async def save_profile(self, profile: UserProfile) -> None:
        self._write_json(self.checked_path("profiles", f"{storage_component(profile.user_id)}.json"), profile.model_dump(mode="json"))

    # ===== Preferences =====

    async def load_preferences(self, user_id: str) -> UserPreferences | None:
        data = self._read_json(self.checked_path("preferences", f"{storage_component(user_id)}.json"))
        return UserPreferences.model_validate(data) if data and data.get("user_id") == user_id else None

    async def save_preferences(self, prefs: UserPreferences) -> None:
        self._write_json(self.checked_path("preferences", f"{storage_component(prefs.user_id)}.json"), prefs.model_dump(mode="json"))

    # ===== History =====

    async def save_interaction(self, record: InteractionRecord) -> None:
        user_id = storage_component(record.user_id)
        interaction_id = storage_component(record.interaction_id)
        user_path = self.checked_path("history", user_id)
        filename = f"{record.timestamp.strftime('%Y%m%d')}_{interaction_id}.json"
        path = self.checked_path("history", user_id, filename)
        user_path.mkdir(exist_ok=True)
        self._write_json(path, record.model_dump(mode="json"))

    async def load_interactions(self, user_id: str, limit: int = 20) -> list[InteractionRecord]:
        user_path = self.checked_path("history", storage_component(user_id))
        if not user_path.exists():
            return []
        records = []
        files = sorted(user_path.glob("*.json"), reverse=True)[:limit]
        for f in files:
            try:
                data = self._read_json(f)
                if data and "interaction_id" in data and data.get("user_id") == user_id:
                    records.append(InteractionRecord.model_validate(data))
            except (ValueError, OSError):
                continue
        return records

    # ===== Cleanup =====

    async def cleanup_old_history(self, user_id: str, retention_days: int = 90) -> int:
        user_path = self.checked_path("history", storage_component(user_id))
        if not user_path.exists():
            return 0
        cutoff = _utcnow_naive() - timedelta(days=retention_days)
        deleted = 0
        for file in user_path.glob("*.json"):
            date_str = file.stem.split("_")[0]
            try:
                if datetime.strptime(date_str, "%Y%m%d") < cutoff:
                    self._checked_file(file).unlink()
                    deleted += 1
            except ValueError:
                continue
        return deleted


# Singleton
_storage: ContextStorage | None = None


def get_context_storage(base_path: str | None = None) -> ContextStorage:
    global _storage
    if _storage is None:
        _storage = ContextStorage(base_path)
    return _storage
