"""Runtime feature flag management with Redis/file persistence."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FeatureFlag(BaseModel):
    """Definition and runtime state for one feature flag."""

    name: str
    enabled: bool = False
    description: str = ""
    rollout_percent: int = Field(default=100, ge=0, le=100)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def is_enabled_for(self, subject_id: str | None = None) -> bool:
        """Evaluate enabled state with deterministic rollout bucketing."""
        if not self.enabled:
            return False
        if self.rollout_percent >= 100:
            return True
        if self.rollout_percent <= 0:
            return False
        if not subject_id:
            return True

        digest = hashlib.sha256(f"{self.name}:{subject_id}".encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) % 100
        return bucket < self.rollout_percent


FEATURE_FLAGS: dict[str, FeatureFlag] = {
    "FEATURE_VISION_FALLBACK": FeatureFlag(
        name="FEATURE_VISION_FALLBACK",
        enabled=True,
        description="Allow vision fallback for brittle UI selectors.",
    ),
    "FEATURE_SKILL_INDUCTION": FeatureFlag(
        name="FEATURE_SKILL_INDUCTION",
        enabled=True,
        description="Enable automatic skill extraction and induction.",
    ),
    "FEATURE_POLICY_INDUCTION": FeatureFlag(
        name="FEATURE_POLICY_INDUCTION",
        enabled=True,
        description="Enable automatic policy induction from successful traces.",
    ),
    "FEATURE_BATCH_MODE": FeatureFlag(
        name="FEATURE_BATCH_MODE",
        enabled=False,
        description="Enable batch processing and batch apply routines.",
    ),
    "FEATURE_OUTCOME_TRACKING": FeatureFlag(
        name="FEATURE_OUTCOME_TRACKING",
        enabled=True,
        description="Enable outcome tracking and feedback loops.",
    ),
    "FEATURE_A_B_TESTING": FeatureFlag(
        name="FEATURE_A_B_TESTING",
        enabled=False,
        description="Enable A/B experiments for matching and policy routing.",
    ),
    "FEATURE_LLM_JUSTIFICATION": FeatureFlag(
        name="FEATURE_LLM_JUSTIFICATION",
        enabled=True,
        description="Use LLM-generated explanations for matching decisions.",
    ),
    "FEATURE_CONFIDENCE_DECAY": FeatureFlag(
        name="FEATURE_CONFIDENCE_DECAY",
        enabled=True,
        description="Decay confidence of stale or unvalidated artifacts.",
    ),
    "FEATURE_WINDOWS_RELIABILITY_GUARD": FeatureFlag(
        name="FEATURE_WINDOWS_RELIABILITY_GUARD",
        enabled=True,
        description="Enable Windows reliability guard for desktop actions.",
    ),
    "FEATURE_REVIEWED_FILL_INTERNAL_EXPERIMENT": FeatureFlag(
        name="FEATURE_REVIEWED_FILL_INTERNAL_EXPERIMENT",
        enabled=False,
        description="Internal reviewed text-fill experiment only; no API/planner route.",
    ),
    "PHASE9_GOLDEN_PATH_ENABLED": FeatureFlag(
        name="PHASE9_GOLDEN_PATH_ENABLED",
        enabled=True,
        description="Enable Phase9 golden-path telemetry and UX contract paths.",
    ),
    "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION": FeatureFlag(
        name="PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
        enabled=False,
        description="Kill-switch to block hand execution at runtime.",
    ),
    "PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE": FeatureFlag(
        name="PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE",
        enabled=False,
        description="Kill-switch to disable teacher/judge external calls.",
    ),
    "PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY": FeatureFlag(
        name="PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY",
        enabled=False,
        description="Kill-switch to block learning artifact apply/promotion actions.",
    ),
    "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM": FeatureFlag(
        name="PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM",
        enabled=False,
        description="Kill-switch to require explicit human confirmation for high-risk actions.",
    ),
    "PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS": FeatureFlag(
        name="PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS",
        enabled=False,
        description="Kill-switch to accept new runs but quarantine execution.",
    ),
    "PHASE10_PERMISSION_SIMULATOR_ENABLED": FeatureFlag(
        name="PHASE10_PERMISSION_SIMULATOR_ENABLED",
        enabled=True,
        description="Enable dev/staging permission simulator controls.",
    ),
    "PHASE10_PERF_LAB_ENABLED": FeatureFlag(
        name="PHASE10_PERF_LAB_ENABLED",
        enabled=True,
        description="Enable internal performance lab payload endpoints.",
    ),
    "PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED": FeatureFlag(
        name="PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED",
        enabled=True,
        description="Enable internal golden-path health badge endpoint.",
    ),
    "PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION": FeatureFlag(
        name="PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION",
        enabled=False,
        description="Kill-switch to stop retry-tier escalation and route failures to DLQ.",
    ),
    "PHASE10_KILL_SWITCH_DISABLE_ORDERED_RETRY": FeatureFlag(
        name="PHASE10_KILL_SWITCH_DISABLE_ORDERED_RETRY",
        enabled=False,
        description="Kill-switch to disable ordered-retry barrier enforcement.",
    ),
    "PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER": FeatureFlag(
        name="PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER",
        enabled=False,
        description="Kill-switch to block remote-runner delegation.",
    ),
}


class FeatureFlagManager:
    """Central manager for runtime flags."""

    _REDIS_KEY = "aria:feature_flags:v1"
    _REDIS_RETRY_COOLDOWN_SECONDS = 5
    _RELOAD_TTL_SECONDS = 10

    def __init__(self) -> None:
        self._flags: dict[str, FeatureFlag] = {
            name: flag.model_copy(deep=True) for name, flag in FEATURE_FLAGS.items()
        }
        self._disk_path = Path("data") / "feature_flags.json"
        self._disk_path.parent.mkdir(parents=True, exist_ok=True)
        self._redis = None
        self._redis_available = True
        self._redis_warned_once = False
        self._redis_retry_after = 0.0
        self._last_reload_at = 0.0
        self._lock = asyncio.Lock()
        self._load_from_disk()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def list_all(self) -> dict[str, FeatureFlag]:
        """Return all known flags."""
        return {name: flag.model_copy(deep=True) for name, flag in self._flags.items()}

    def is_enabled(
        self,
        flag_name: str,
        *,
        subject_id: str | None = None,
    ) -> bool:
        """Evaluate one flag."""
        env_name = f"ARIA_FLAG_{flag_name}"
        env_override = _safe_getenv(env_name)
        if env_override is not None:
            return env_override

        flag = self._flags.get(flag_name)
        if flag is None:
            return False
        return flag.is_enabled_for(subject_id)

    def enable(self, flag_name: str, *, rollout_percent: int = 100) -> FeatureFlag:
        """Enable one flag and persist."""
        return self.set_flag(flag_name, enabled=True, rollout_percent=rollout_percent)

    def disable(self, flag_name: str) -> FeatureFlag:
        """Disable one flag and persist."""
        return self.set_flag(flag_name, enabled=False)

    def set_flag(
        self,
        flag_name: str,
        *,
        enabled: bool,
        rollout_percent: int | None = None,
    ) -> FeatureFlag:
        """Set one flag and persist."""
        if flag_name not in self._flags:
            msg = f"Unknown flag: {flag_name}"
            raise ValueError(msg)

        flag = self._flags[flag_name]
        flag.enabled = enabled
        if rollout_percent is not None:
            if rollout_percent < 0 or rollout_percent > 100:
                msg = "rollout_percent must be between 0 and 100"
                raise ValueError(msg)
            flag.rollout_percent = rollout_percent
        flag.updated_at = datetime.now(UTC)

        self._persist_sync()
        logger.info(
            "Feature flag updated",
            flag=flag_name,
            enabled=enabled,
            rollout_percent=flag.rollout_percent,
        )
        return flag.model_copy(deep=True)

    async def aset_flag(
        self,
        flag_name: str,
        *,
        enabled: bool,
        rollout_percent: int | None = None,
    ) -> FeatureFlag:
        """Async variant of set_flag."""
        if flag_name not in self._flags:
            msg = f"Unknown flag: {flag_name}"
            raise ValueError(msg)

        flag = self._flags[flag_name]
        flag.enabled = enabled
        if rollout_percent is not None:
            if rollout_percent < 0 or rollout_percent > 100:
                msg = "rollout_percent must be between 0 and 100"
                raise ValueError(msg)
            flag.rollout_percent = rollout_percent
        flag.updated_at = datetime.now(UTC)

        await self._persist_async()
        return flag.model_copy(deep=True)

    async def reload(self) -> None:
        """Refresh flags from Redis and disk."""
        await self._load_from_redis()
        self._load_from_disk()
        self._last_reload_at = time.monotonic()

    async def reload_if_stale(self, *, force: bool = False) -> None:
        """Reload flags with lightweight TTL throttling."""
        if force:
            await self.reload()
            return
        now = time.monotonic()
        if (now - self._last_reload_at) < self._RELOAD_TTL_SECONDS:
            return
        await self.reload()

    async def aclose(self) -> None:
        """Close external resources held by the manager."""
        await self._close_redis()

    def close(self) -> None:
        """Sync close helper for non-async callers."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(self.aclose())
            return
        loop.create_task(self.aclose())

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load_from_disk(self) -> None:
        if not self._disk_path.exists():
            return
        try:
            payload = json.loads(self._disk_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                return
            for name, raw in payload.items():
                if name in self._flags and isinstance(raw, dict):
                    self._flags[name] = FeatureFlag.model_validate(raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load feature flags from disk", error=str(exc))

    def _persist_disk(self) -> None:
        payload = {
            name: flag.model_dump(mode="json")
            for name, flag in sorted(self._flags.items(), key=lambda item: item[0])
        }
        self._disk_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    async def _get_redis(self):  # noqa: ANN202
        if not self._redis_available:
            if time.monotonic() < self._redis_retry_after:
                return None
            self._redis_available = True
        if self._redis is not None:
            return self._redis
        try:
            import redis.asyncio as redis  # type: ignore[import-untyped]
        except Exception:
            self._redis_available = False
            self._redis_retry_after = time.monotonic() + self._REDIS_RETRY_COOLDOWN_SECONDS
            return None

        settings = get_settings().redis
        self._redis = redis.Redis(
            host=settings.host,
            port=settings.port,
            db=settings.db,
            password=settings.password,
            decode_responses=True,
        )
        return self._redis

    def _mark_redis_unavailable(self, *, error: Exception, op: str) -> None:
        self._redis_available = False
        self._redis = None
        self._redis_retry_after = time.monotonic() + self._REDIS_RETRY_COOLDOWN_SECONDS
        if not self._redis_warned_once:
            logger.warning(
                "Feature flag Redis unavailable; falling back to disk-only mode",
                operation=op,
                error=str(error),
            )
            self._redis_warned_once = True

    def _mark_redis_restored(self) -> None:
        if not self._redis_warned_once:
            return
        logger.info("Feature flag Redis connectivity restored")
        self._redis_warned_once = False

    async def _close_redis(self) -> None:
        if self._redis is None:
            return
        try:
            await self._redis.aclose()
        except AttributeError:
            await self._redis.close()
        finally:
            self._redis = None

    async def _load_from_redis(self) -> None:
        redis_client = await self._get_redis()
        if redis_client is None:
            return
        try:
            raw = await redis_client.get(self._REDIS_KEY)
            self._mark_redis_restored()
            if not raw:
                return
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                return
            for name, item in payload.items():
                if name in self._flags and isinstance(item, dict):
                    self._flags[name] = FeatureFlag.model_validate(item)
        except Exception as exc:  # noqa: BLE001
            self._mark_redis_unavailable(error=exc, op="load")

    async def _persist_async(self) -> None:
        async with self._lock:
            self._persist_disk()
            redis_client = await self._get_redis()
            if redis_client is None:
                return
            payload = {
                name: flag.model_dump(mode="json")
                for name, flag in self._flags.items()
            }
            try:
                await redis_client.set(self._REDIS_KEY, json.dumps(payload, ensure_ascii=False))
                self._mark_redis_restored()
            except Exception as exc:  # noqa: BLE001
                self._mark_redis_unavailable(error=exc, op="persist")

    def _persist_sync(self) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            async def _persist_and_close() -> None:
                await self._persist_async()
                await self._close_redis()

            asyncio.run(_persist_and_close())
            return

        loop.create_task(self._persist_async())


_manager: FeatureFlagManager | None = None


def get_feature_flag_manager() -> FeatureFlagManager:
    """Get process-wide feature flag manager."""
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = FeatureFlagManager()
    return _manager


def is_feature_enabled(flag_name: str, *, subject_id: str | None = None) -> bool:
    """Convenience helper to query one feature flag."""
    return get_feature_flag_manager().is_enabled(flag_name, subject_id=subject_id)


def _safe_getenv(name: str) -> bool | None:
    import os

    value = os.getenv(name)
    if value is None:
        return None
    lowered = value.strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    return None
