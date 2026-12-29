"""Feature-flag rollout plumbing for policy patch activation and rollback."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import RunIdentity

_ROLLOUT_LEVELS = {0, 5, 25, 100}


class PatchScopeType(StrEnum):
    """Scope used for policy patch feature flags."""

    GLOBAL = "global"
    USER = "user"
    AGENT = "agent"
    TOOL = "tool"
    DOMAIN = "domain"


@dataclass(slots=True, frozen=True)
class PatchFlagContext:
    """Context used to evaluate whether a policy patch is active."""

    user_id_hash: str
    agent_id: str = ""
    tool_name: str = ""
    domain: str = ""


@dataclass(slots=True)
class PolicyPatchFeatureFlag:
    """Feature flag attached to one policy patch."""

    feature_flag_id: str
    patch_id: str
    enabled: bool
    rollout_percent: int
    scope: PatchScopeType = PatchScopeType.GLOBAL
    scope_value: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

    def matches_scope(self, context: PatchFlagContext) -> bool:
        """Return whether context matches scope target."""
        value = str(self.scope_value or "").strip()
        if self.scope == PatchScopeType.GLOBAL:
            return True
        if self.scope == PatchScopeType.USER:
            return not value or value == context.user_id_hash
        if self.scope == PatchScopeType.AGENT:
            return bool(context.agent_id) and value == context.agent_id
        if self.scope == PatchScopeType.TOOL:
            return bool(context.tool_name) and value == context.tool_name
        if self.scope == PatchScopeType.DOMAIN:
            return bool(context.domain) and value == context.domain
        return False

    def bucket_allows(self, context: PatchFlagContext) -> bool:
        """Deterministic rollout gate for matching context."""
        if self.rollout_percent >= 100:
            return True
        if self.rollout_percent <= 0:
            return False
        subject = (
            f"{self.feature_flag_id}|{context.user_id_hash}|{context.agent_id}|"
            f"{context.tool_name}|{context.domain}"
        )
        digest = hashlib.sha256(subject.encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) % 100
        return bucket < self.rollout_percent

    def is_enabled_for(self, context: PatchFlagContext) -> bool:
        """Final activation decision for a context."""
        return bool(self.enabled and self.matches_scope(context) and self.bucket_allows(context))


class PolicyPatchFlagRegistry:
    """In-memory policy patch feature-flag manager with rollout events."""

    def __init__(self, *, producer: Any | None = None, schema_version: str = "1.0") -> None:
        self._flags_by_patch_id: dict[str, PolicyPatchFeatureFlag] = {}
        self._producer = producer
        self._schema_version = str(schema_version)

    async def create_flag(
        self,
        *,
        patch_id: str,
        rollout_percent: int,
        enabled: bool = True,
        scope: PatchScopeType = PatchScopeType.GLOBAL,
        scope_value: str | None = None,
        metadata: dict[str, Any] | None = None,
        feature_flag_id: str | None = None,
        identity: RunIdentity | None = None,
    ) -> PolicyPatchFeatureFlag:
        """Create or replace policy patch flag and emit rollout event."""
        _validate_rollout_percent(rollout_percent)
        flag = PolicyPatchFeatureFlag(
            feature_flag_id=str(feature_flag_id or f"patch_flag_{uuid4().hex[:10]}"),
            patch_id=str(patch_id),
            enabled=bool(enabled),
            rollout_percent=int(rollout_percent),
            scope=scope,
            scope_value=str(scope_value) if scope_value is not None else None,
            metadata=dict(metadata or {}),
        )
        self._flags_by_patch_id[flag.patch_id] = flag
        if identity is not None:
            await self._emit_rollout_event(
                identity=identity,
                action="flag_created",
                reason="create_or_update",
                payload={
                    "feature_flag_id": flag.feature_flag_id,
                    "patch_id": flag.patch_id,
                    "enabled": flag.enabled,
                    "rollout_percent": flag.rollout_percent,
                    "scope": flag.scope.value,
                    "scope_value": flag.scope_value,
                    "metadata": flag.metadata,
                },
            )
        return flag

    def get_flag(self, patch_id: str) -> PolicyPatchFeatureFlag | None:
        """Return current flag for patch."""
        return self._flags_by_patch_id.get(str(patch_id))

    def is_patch_enabled(self, *, patch_id: str, context: PatchFlagContext) -> bool:
        """Return whether policy patch is active for a context."""
        flag = self.get_flag(patch_id)
        if flag is None:
            return False
        return flag.is_enabled_for(context)

    async def rollback_patch(
        self,
        *,
        patch_id: str,
        reason: str,
        identity: RunIdentity,
    ) -> bool:
        """Disable policy patch flag and emit rollback event."""
        flag = self.get_flag(patch_id)
        if flag is None:
            return False
        flag.enabled = False
        await self._emit_rollout_event(
            identity=identity,
            action="flag_rollback",
            reason=str(reason),
            payload={
                "feature_flag_id": flag.feature_flag_id,
                "patch_id": flag.patch_id,
                "enabled": flag.enabled,
                "rollout_percent": flag.rollout_percent,
                "scope": flag.scope.value,
                "scope_value": flag.scope_value,
            },
        )
        return True

    async def _emit_rollout_event(
        self,
        *,
        identity: RunIdentity,
        action: str,
        reason: str,
        payload: dict[str, Any],
    ) -> None:
        if self._producer is None:
            return
        event_payload = {
            "action": str(action),
            "reason": str(reason),
            "payload": payload,
        }
        message = {
            "schema_version": self._schema_version,
            "event_id": f"evt_{uuid4().hex}",
            "timestamp": datetime.now(UTC).isoformat(),
            "trace_id": identity.trace_id,
            "run_id": identity.run_id,
            "step_id": identity.step_id,
            "agent_id": identity.agent_id,
            "user_id_hash": identity.user_id_hash,
            "payload": event_payload,
        }
        await self._producer.produce(
            topic=KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
            message=message,
            error_payload=event_payload,
        )


def _validate_rollout_percent(rollout_percent: int) -> None:
    value = int(rollout_percent)
    if value not in _ROLLOUT_LEVELS:
        msg = f"rollout_percent must be one of {sorted(_ROLLOUT_LEVELS)}"
        raise ValueError(msg)
