"""
User Context Manager for ARIA.

Central manager for identity, profile, preferences, session, and history.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from aria.core.user_context.schema import (
    InteractionRecord,
    SessionContext,
    UserIdentity,
    UserPreferences,
    UserProfile,
)
from aria.core.user_context.storage import ContextStorage, get_context_storage

logger = logging.getLogger(__name__)


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _resolve_default_user_id(user_id: str | None) -> str:
    if user_id:
        return user_id
    try:
        from aria.config.settings import get_settings

        configured = get_settings().user_context.default_user_id
        if configured:
            return configured
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to read default user id from settings: %s", exc)
    return "default_user"


class ContextNotLoadedError(Exception):
    pass


class UserContextManager:
    """Central manager for user context."""

    def __init__(self, user_id: str | None = None, storage: ContextStorage | None = None) -> None:
        self.user_id = _resolve_default_user_id(user_id)

        self.storage = storage or get_context_storage()
        self._identity: UserIdentity | None = None
        self._profile: UserProfile | None = None
        self._preferences: UserPreferences | None = None
        self._session: SessionContext | None = None
        self._loaded = False

    @property
    def identity(self) -> UserIdentity:
        if not self._identity:
            raise ContextNotLoadedError("Identity not loaded. Call load() first.")
        return self._identity

    @property
    def profile(self) -> UserProfile | None:
        return self._profile

    @property
    def preferences(self) -> UserPreferences:
        if not self._preferences:
            return UserPreferences.defaults(self.user_id)
        return self._preferences

    @property
    def session(self) -> SessionContext | None:
        return self._session

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    # ===== Load/Save =====

    async def load(self) -> None:
        self._identity = await self.storage.load_identity(self.user_id)
        if not self._identity:
            self._identity = UserIdentity(user_id=self.user_id, name=self.user_id)
            await self.storage.save_identity(self._identity)
        self._profile = await self.storage.load_profile(self.user_id)
        self._preferences = await self.storage.load_preferences(self.user_id)
        self._loaded = True

    async def save(self) -> None:
        if self._identity:
            await self.storage.save_identity(self._identity)
        if self._profile:
            await self.storage.save_profile(self._profile)
        if self._preferences:
            await self.storage.save_preferences(self._preferences)

    # ===== Identity =====

    async def update_identity(self, name: str | None = None, email: str | None = None) -> None:
        if name:
            self.identity.name = name
        if email:
            self.identity.email = email
        self.identity.touch()
        await self.storage.save_identity(self.identity)

    # ===== Profile =====

    async def set_profile(self, profile: UserProfile) -> None:
        profile.user_id = self.user_id
        profile.updated_at = _utcnow_naive()
        self._profile = profile
        await self.storage.save_profile(profile)

    async def update_profile(self, **updates: Any) -> None:
        if not self._profile:
            raise ContextNotLoadedError("No profile to update")
        for key, value in updates.items():
            if hasattr(self._profile, key):
                setattr(self._profile, key, value)
        self._profile.updated_at = _utcnow_naive()
        await self.storage.save_profile(self._profile)

    # ===== Preferences =====

    async def update_preference(self, key: str, value: Any) -> None:
        if not self._preferences:
            self._preferences = UserPreferences.defaults(self.user_id)
        if hasattr(self._preferences, key):
            setattr(self._preferences, key, value)
            self._preferences.updated_at = _utcnow_naive()
            await self.storage.save_preferences(self._preferences)

    async def set_domain_preference(self, domain: str, key: str, value: Any) -> None:
        if not self._preferences:
            self._preferences = UserPreferences.defaults(self.user_id)
        self._preferences.set_domain_pref(domain, key, value)
        await self.storage.save_preferences(self._preferences)

    def get_domain_preference(self, domain: str, key: str, default: Any = None) -> Any:
        return self.preferences.get_domain_pref(domain, key, default)

    # ===== Session =====

    def start_session(self, domain: str | None = None) -> SessionContext:
        self._session = SessionContext(
            session_id=f"sess_{_utcnow_naive().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
            user_id=self.user_id,
            current_domain=domain,
        )
        return self._session

    def end_session(self) -> None:
        if self._session:
            self._session = None

    def get_or_create_session(self, domain: str | None = None) -> SessionContext:
        timeout = 60
        try:
            from aria.config.settings import get_settings
            timeout = get_settings().user_context.session.timeout_minutes
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to read session timeout from settings: %s", exc)
        if self._session and not self._session.is_expired(timeout):
            self._session.touch()
            return self._session
        return self.start_session(domain)

    # ===== History =====

    async def record_interaction(
        self, user_input: str, system_response: str, domain: str, task_type: str, success: bool, error: str | None = None,
    ) -> InteractionRecord:
        if not self._session:
            self._session = self.start_session(domain)
        record = InteractionRecord(
            interaction_id=f"int_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            session_id=self._session.session_id,
            user_input=user_input,
            system_response=system_response,
            domain=domain,
            task_type=task_type,
            success=success,
            error=error,
        )
        await self.storage.save_interaction(record)
        self._session.interactions_count += 1
        return record

    async def get_recent_interactions(self, limit: int = 20) -> list[InteractionRecord]:
        return await self.storage.load_interactions(self.user_id, limit)

    # ===== Context for Prompts =====

    def get_context_for_prompt(self) -> dict[str, Any]:
        context: dict[str, Any] = {
            "user": {"id": self.user_id, "name": self.identity.name if self._identity else self.user_id},
            "preferences": {
                "language": self.preferences.language.value,
                "response_style": self.preferences.response_style.value,
                "confirm_before_submit": self.preferences.confirm_before_submit,
            },
        }
        if self._profile:
            context["profile"] = {
                "headline": self._profile.headline,
                "location": self._profile.location.city if self._profile.location else None,
                "top_skills": [s.name for s in self._profile.get_top_skills(5)],
                "experience_years": round(self._profile.get_total_experience_years(), 1),
                "current_position": (
                    f"{self._profile.get_current_position().title} at {self._profile.get_current_position().company}"
                    if self._profile.get_current_position() else None
                ),
            }
            if self._profile.job_preferences:
                context["job_preferences"] = {
                    "target_roles": self._profile.job_preferences.target_roles,
                    "needs_sponsorship": self._profile.job_preferences.needs_sponsorship,
                }
        if self._session:
            context["session"] = {
                "id": self._session.session_id,
                "domain": self._session.current_domain,
                "current_goal": self._session.current_goal,
                "recent_messages": self._session.get_recent_messages(3),
            }
        return context

    def get_resume_text(self) -> str | None:
        if not self._profile:
            return None
        parts = [f"# {self._profile.display_name}"]
        if self._profile.headline:
            parts.append(self._profile.headline)
        if self._profile.summary:
            parts.append(f"\n## Summary\n{self._profile.summary}")
        if self._profile.skills:
            parts.append("\n## Skills")
            parts.extend(f"- {s.name} ({s.level.value})" for s in self._profile.get_top_skills(20))
        if self._profile.experience:
            parts.append("\n## Experience")
            for exp in self._profile.experience:
                parts.append(f"\n### {exp.title} at {exp.company}")
                parts.append(f"{exp.start_date} - {exp.end_date or 'Present'}")
                if exp.description:
                    parts.append(exp.description)
        if self._profile.education:
            parts.append("\n## Education")
            for edu in self._profile.education:
                parts.append(f"- {edu.degree} in {edu.field_of_study or 'N/A'}, {edu.institution}")
        return "\n".join(parts)


# Singleton
_managers: dict[str, UserContextManager] = {}


def get_user_context_manager(user_id: str | None = None) -> UserContextManager:
    uid = _resolve_default_user_id(user_id)
    if uid not in _managers:
        _managers[uid] = UserContextManager(uid)
    return _managers[uid]


async def get_loaded_context(user_id: str | None = None) -> UserContextManager:
    manager = get_user_context_manager(user_id)
    if not manager.is_loaded:
        await manager.load()
    return manager
