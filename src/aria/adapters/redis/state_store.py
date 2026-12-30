"""Redis state store for ARIA."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import random
import time
from datetime import datetime
from typing import Any
from uuid import uuid4

import redis.asyncio as redis
from redis.exceptions import RedisError

from aria.adapters.redis.types import LockLeaseResult, TransitionOutcome
from aria.config import get_settings
from aria.core.resilience.circuit_breaker import get_circuit_breaker
from aria.core.resilience.infra_autostart import ensure_infra_services
from aria.utils.logging import get_logger

logger = get_logger(__name__)


_LEGACY_HITL_PENDING_SET_KEY = "aria:hitl:pending"
_LEGACY_HITL_PENDING_ZSET_KEY = "aria:hitl:pending_by_expiry"


def _validate_rate_reservation(limit: int, window_seconds: int, cost: int) -> None:
    if any(type(n) is not int or not 1 <= n <= 1_000_000_000 for n in (limit, window_seconds, cost)):
        raise ValueError("invalid_rate_limit_reservation")


def _deep_copy(value: Any) -> Any:  # noqa: ANN401
    """Return a JSON-safe deep copy for in-memory fallback values."""
    return json.loads(json.dumps(value, ensure_ascii=False))


def _safe_json_loads(data: str, *, key: str) -> Any | None:  # noqa: ANN401
    """Safely parse JSON payloads loaded from Redis."""
    try:
        return json.loads(data)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Invalid JSON payload in Redis state store",
            key=key,
            error=str(exc),
        )
        return None


def _hitl_decision_state_from_action(action: str | None) -> str | None:
    normalized = str(action or "").strip().lower()
    if normalized in {"approve", "correct", "completed"}:
        return "approved"
    if normalized == "reject":
        return "rejected"
    if normalized == "cancel":
        return "cancelled"
    return None


def _parse_hitl_transition_payload(raw: Any, *, fallback_session_id: str) -> dict[str, Any]:  # noqa: ANN401
    if isinstance(raw, str):
        try:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return payload
        except Exception:  # noqa: BLE001
            pass
    if isinstance(raw, (int, bool)):
        return {"changed": bool(raw), "session_id": fallback_session_id}
    if isinstance(raw, dict):
        return raw
    return {"changed": False, "session_id": fallback_session_id}


def _normalize_transition_id(raw: str | None) -> str:
    """Return a stable transition id or generated fallback."""
    value = str(raw or "").strip()
    return value or f"trn-{uuid4().hex}"


def _hash_key_for_log(key: str) -> str:
    """Return a short deterministic hash to avoid leaking raw lock keys."""
    digest = hashlib.sha256(str(key).encode("utf-8")).hexdigest()
    return digest[:12]


def _coerce_int(value: Any, default: int = 0) -> int:  # noqa: ANN401
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


class StateStore:
    """Async Redis state store for ARIA."""

    def __init__(self) -> None:
        """Initialize the state store with Redis settings."""
        self.settings = get_settings().redis
        self._client: redis.Redis | None = None
        self._prefixes = dict(self.settings.key_prefixes or {})
        self._prefixes.setdefault("session", "session")
        self._prefixes.setdefault("memory", "memory")
        self._prefixes.setdefault("cache", "cache")
        self._prefixes.setdefault("flag", "flag")
        self._prefixes.setdefault("hitl", "aria:hitl")
        self._prefixes.setdefault("idempotency", "idempotency")
        self._prefixes.setdefault("lock", "aria:lock")
        self._prefixes.setdefault("fence", "aria:fence")
        self._prefixes.setdefault("retry", "aria:retry")
        self._ttls = dict(self.settings.ttl_defaults or {})
        self._ttls.setdefault("session_state", 86400)
        self._ttls.setdefault("working_memory", 14400)
        self._ttls.setdefault("cache", 3600)
        self._ttls.setdefault("llm_cache", 900)
        self._ttls.setdefault("idempotency", 3600)
        self._ttls.setdefault("lock_lease_ms", 30000)
        self._ttls.setdefault("ordered_retry_marker", 600)

    async def connect(self) -> None:
        """Initialize Redis connection."""
        if self._client is not None:
            return
        self._client = redis.Redis(
            host=self.settings.host,
            port=self.settings.port,
            db=self.settings.db,
            password=self.settings.password,
            decode_responses=True,
        )
        await self._client.ping()
        logger.info("StateStore connected", host=self.settings.host, port=self.settings.port)

    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._client is not None:
            await self._client.aclose()
        self._client = None

    async def _execute(
        self,
        method: str,
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if self._client is None:
            await self.connect()
        if self._client is None:
            msg = "Redis client failed to initialize"
            raise RuntimeError(msg)
        breaker = get_circuit_breaker("redis")
        if not breaker.allow_request():
            raise RuntimeError("Redis circuit breaker open")
        retry_profile = str(kwargs.pop("retry_profile", "default") or "default")
        retry_policy = self._resolve_retry_policy(retry_profile=retry_profile)
        retries = int(kwargs.pop("retries", retry_policy["max_attempts"]) or retry_policy["max_attempts"])
        retries = max(1, retries)
        attempt = 0
        while True:
            try:
                func = getattr(self._client, method)
                result = await func(*args, **kwargs)
                breaker.record_success()
                return result
            except RedisError as exc:
                attempt += 1
                breaker.record_failure()
                logger.warning(
                    "Redis operation failed",
                    error=str(exc),
                    attempt=attempt,
                    method=method,
                )
                if attempt >= retries:
                    # Force reconnect/failover path on next `get_state_store()` call.
                    try:
                        await self.disconnect()
                    except Exception as disconnect_exc:  # noqa: BLE001
                        logger.warning(
                            "Failed to disconnect Redis after operation failure",
                            method=method,
                            error=str(disconnect_exc),
                        )
                    raise
                base_delay = float(retry_policy["base_delay"])
                max_delay = float(retry_policy["max_delay"])
                jitter_ratio = float(retry_policy["jitter_ratio"])
                delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
                if delay > 0 and jitter_ratio > 0:
                    jitter_low = max(0.0, 1.0 - jitter_ratio)
                    jitter_high = 1.0 + jitter_ratio
                    delay = delay * random.uniform(jitter_low, jitter_high)
                if delay > 0:
                    await asyncio.sleep(delay)
            except (OSError, TypeError) as exc:
                breaker.record_failure()
                logger.exception(
                    "Unexpected error in Redis operation",
                    error=str(exc),
                    method=method,
                )
                raise

    def _resolve_retry_policy(self, *, retry_profile: str) -> dict[str, float | int]:
        """Resolve bounded retry policy for Redis operations."""
        profile = str(retry_profile or "default").strip().lower()
        if profile == "lock_renew":
            max_attempts = max(1, int(getattr(self.settings, "lock_retry_max_attempts", 1) or 1))
            base_delay = max(0.0, float(getattr(self.settings, "lock_retry_base_delay_seconds", 0.05) or 0.0))
            max_delay = max(base_delay, float(getattr(self.settings, "lock_retry_max_delay_seconds", 0.1) or base_delay))
            jitter_ratio = max(0.0, float(getattr(self.settings, "lock_retry_jitter_ratio", 0.0) or 0.0))
            return {
                "max_attempts": max_attempts,
                "base_delay": base_delay,
                "max_delay": max_delay,
                "jitter_ratio": jitter_ratio,
            }

        max_attempts = max(1, int(getattr(self.settings, "retry_max_attempts", 3) or 1))
        base_delay = max(0.0, float(getattr(self.settings, "retry_base_delay_seconds", 0.2) or 0.0))
        max_delay = max(base_delay, float(getattr(self.settings, "retry_max_delay_seconds", 1.0) or base_delay))
        jitter_ratio = max(0.0, float(getattr(self.settings, "retry_jitter_ratio", 0.1) or 0.0))
        return {
            "max_attempts": max_attempts,
            "base_delay": base_delay,
            "max_delay": max_delay,
            "jitter_ratio": jitter_ratio,
        }

    def _prefix(self, prefix_key: str, suffix: str) -> str:
        prefix = self._prefixes.get(prefix_key, prefix_key)
        return f"{prefix}:{suffix}"

    def _ttl(self, ttl_key: str, default: int) -> int:
        return int(self._ttls.get(ttl_key, default))

    def _key_hitl_pending_set(self) -> str:
        return self._prefix("hitl", "pending")

    def _key_hitl_pending_zset(self) -> str:
        return self._prefix("hitl", "pending_by_expiry")

    def _key_lock(self, name: str) -> str:
        return self._prefix("lock", name)

    def _key_fence_counter(self, name: str) -> str:
        return self._prefix("fence", name)

    def _key_order_retry_marker(self, order_key: str) -> str:
        return self._prefix("retry", f"order:{order_key}:marker")

    def _key_order_retry_queue(self, order_key: str) -> str:
        return self._prefix("retry", f"order:{order_key}:queue")

    def _iter_hitl_pending_set_keys(self) -> tuple[str, ...]:
        primary = self._key_hitl_pending_set()
        legacy_enabled = bool(getattr(self.settings, "hitl_pending_legacy_fallback", False))
        if not legacy_enabled or primary == _LEGACY_HITL_PENDING_SET_KEY:
            return (primary,)
        return (primary, _LEGACY_HITL_PENDING_SET_KEY)

    def _iter_hitl_pending_zset_keys(self) -> tuple[str, ...]:
        primary = self._key_hitl_pending_zset()
        legacy_enabled = bool(getattr(self.settings, "hitl_pending_legacy_fallback", False))
        if not legacy_enabled or primary == _LEGACY_HITL_PENDING_ZSET_KEY:
            return (primary,)
        return (primary, _LEGACY_HITL_PENDING_ZSET_KEY)

    async def _cleanup_hitl_pending_legacy_aliases(self, session_id: str) -> None:
        """Remove stale HITL pending entries from legacy aliases when fallback is enabled."""
        sid = str(session_id)
        primary_set = self._key_hitl_pending_set()
        primary_zset = self._key_hitl_pending_zset()
        for pending_set_key in self._iter_hitl_pending_set_keys():
            if pending_set_key == primary_set:
                continue
            await self._execute("srem", pending_set_key, sid)
        for pending_zset_key in self._iter_hitl_pending_zset_keys():
            if pending_zset_key == primary_zset:
                continue
            await self._execute("zrem", pending_zset_key, sid)

    async def get_server_time(self) -> float:
        """Return Redis server time for cross-worker consistent comparisons."""
        raw = await self._execute("time", retry_profile="lock_renew")
        if isinstance(raw, (list, tuple)) and len(raw) >= 2:
            seconds = int(raw[0])
            microseconds = int(raw[1])
            return float(seconds) + (float(microseconds) / 1_000_000.0)
        return time.time()

    # Session State
    async def set_session_state(self, session_id: str, state: dict[str, Any]) -> None:
        """Store session state in Redis with TTL."""
        key = self._prefix("session", session_id)
        payload = json.dumps(state, ensure_ascii=False)
        await self._execute("setex", key, self._ttl("session_state", 86400), payload)

    async def get_session_state(self, session_id: str) -> dict[str, Any] | None:
        """Retrieve session state from Redis."""
        key = self._prefix("session", session_id)
        data = await self._execute("get", key)
        if not data:
            return None
        payload = _safe_json_loads(data, key=key)
        return payload if isinstance(payload, dict) else None

    # Working Memory
    async def push_to_memory(
        self,
        session_id: str,
        item: dict[str, Any],
        max_items: int = 100,
    ) -> None:
        """Push an item to the working memory list."""
        key = self._prefix("memory", session_id)
        payload = json.dumps(item, ensure_ascii=False)
        await self._execute("lpush", key, payload)
        await self._execute("ltrim", key, 0, max_items - 1)
        # Read TTL from config, fallback to 14400 if not set
        try:
            from aria.config import get_settings  # noqa: PLC0415
            config_ttl = get_settings().memory.tiers.working.ttl
        except Exception:
            config_ttl = 14400
        await self._execute("expire", key, self._ttl("working_memory", config_ttl))

    async def get_memory(self, session_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Retrieve recent items from working memory."""
        key = self._prefix("memory", session_id)
        items = await self._execute("lrange", key, 0, limit - 1)
        parsed: list[dict[str, Any]] = []
        for index, item in enumerate(items):
            payload = _safe_json_loads(item, key=f"{key}[{index}]")
            if isinstance(payload, dict):
                parsed.append(payload)
        return parsed

    async def clear_memory(self, session_id: str) -> None:
        """Clear all items from the session's working memory."""
        key = self._prefix("memory", session_id)
        await self._execute("delete", key)

    # Cache
    async def cache_set(
        self,
        key: str,
        value: dict[str, Any] | list[Any] | str | float | bool | None,  # noqa: FBT001
        ttl: int | None = None,
    ) -> None:
        """Store a value in the cache with optional TTL."""
        cache_key = self._prefix("cache", key)
        payload = json.dumps(value, ensure_ascii=False)
        await self._execute("setex", cache_key, ttl or self._ttl("cache", 3600), payload)

    async def cache_get(self, key: str) -> dict[str, Any] | list[Any] | str | int | float | None:
        """Retrieve a value from the cache."""
        cache_key = self._prefix("cache", key)
        data = await self._execute("get", cache_key)
        if not data:
            return None
        return _safe_json_loads(data, key=cache_key)

    async def reserve_rate_limit(self, key: str, *, limit: int, window_seconds: int, cost: int) -> tuple[bool, int, float]:
        """Atomically reserve a fixed-window quota using Redis server time.

        Keep the legacy cache schema for read/reset compatibility. Do not retry
        an ambiguous write; callers must fail closed if the reservation is lost.
        """
        _validate_rate_reservation(limit, window_seconds, cost)
        script = """
local now_parts = redis.call('TIME')
local now = tonumber(now_parts[1]) + tonumber(now_parts[2]) / 1000000
local limit, window, cost = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local count, start = 0, now
local raw = redis.call('GET', KEYS[1])
if raw then
    local ok, value = pcall(cjson.decode, raw)
    if not ok or type(value) ~= 'table' or type(value.count) ~= 'number'
       or type(value.window_start) ~= 'number' or value.count < 0
       or value.count ~= math.floor(value.count)
       or value.window_start <= 0 or value.window_start > now then
        return redis.error_reply('INVALID_RATE_LIMIT_STATE')
    end
    if now - value.window_start < window then
        count, start = value.count, value.window_start
    end
end
local expires = start + window
if count + cost > limit then
    return {0, math.max(0, limit-count), tostring(expires)}
end
count = count + cost
redis.call('PSETEX', KEYS[1], math.max(1, math.ceil((expires-now)*1000)),
           cjson.encode({count=count, window_start=start}))
return {1, limit-count, tostring(expires)}
"""
        result = await self._execute(
            "eval", script, 1, self._prefix("cache", key), limit, window_seconds, cost, retries=1,
        )
        return bool(result[0]), int(result[1]), float(result[2])

    async def cache_delete(self, key: str) -> None:
        """Delete a value from the cache."""
        cache_key = self._prefix("cache", key)
        await self._execute("delete", cache_key)

    # Flags
    async def set_flag(
        self,
        name: str,
        *,
        value: bool = True,
        ttl: int | None = None,
    ) -> None:
        """Set a boolean flag with optional TTL."""
        key = self._prefix("flag", name)
        await self._execute("setex", key, ttl or self._ttl("flag", 600), "1" if value else "0")

    async def get_flag(self, name: str) -> bool:
        """Retrieve a boolean flag value."""
        key = self._prefix("flag", name)
        value = await self._execute("get", key)
        return value == "1"

    # Ordered retry barriers
    async def mark_order_key_in_retry(self, order_key: str, *, ttl_seconds: int) -> None:
        """Mark order key as in-retry with TTL."""
        key = self._key_order_retry_marker(str(order_key))
        ttl = max(30, int(ttl_seconds or self._ttl("ordered_retry_marker", 600)))
        await self._execute("setex", key, ttl, "1")

    async def is_order_key_in_retry(self, order_key: str) -> bool:
        """Return true when order key is currently in-retry."""
        key = self._key_order_retry_marker(str(order_key))
        return bool(await self._execute("exists", key))

    async def append_order_key_pending_event(
        self,
        order_key: str,
        event_id: str,
        *,
        max_items: int = 256,
    ) -> None:
        """Append pending event id for an order key (bounded)."""
        queue_key = self._key_order_retry_queue(str(order_key))
        marker_key = self._key_order_retry_marker(str(order_key))
        await self._execute("rpush", queue_key, str(event_id))
        await self._execute("ltrim", queue_key, -max(1, int(max_items)), -1)
        ttl = await self._execute("ttl", marker_key)
        ttl_seconds = max(30, int(ttl if isinstance(ttl, int) and ttl > 0 else self._ttl("ordered_retry_marker", 600)))
        await self._execute("expire", queue_key, ttl_seconds)

    async def remove_order_key_pending_event(self, order_key: str, event_id: str) -> None:
        """Remove one pending event id from order-key queue."""
        queue_key = self._key_order_retry_queue(str(order_key))
        await self._execute("lrem", queue_key, 1, str(event_id))

    async def order_key_pending_count(self, order_key: str) -> int:
        """Return pending queue length for order-key."""
        queue_key = self._key_order_retry_queue(str(order_key))
        count = await self._execute("llen", queue_key)
        return int(count or 0)

    async def drain_order_key_pending(self, order_key: str, *, limit: int = 256) -> list[str]:
        """Pop and return pending event ids for an order key."""
        queue_key = self._key_order_retry_queue(str(order_key))
        max_items = max(1, int(limit))
        events: list[str] = []
        for _ in range(max_items):
            item = await self._execute("lpop", queue_key)
            if item is None:
                break
            events.append(str(item))
        return events

    async def clear_order_key_retry(self, order_key: str) -> None:
        """Clear ordered retry marker and pending queue."""
        marker_key = self._key_order_retry_marker(str(order_key))
        queue_key = self._key_order_retry_queue(str(order_key))
        await self._execute("delete", marker_key)
        await self._execute("delete", queue_key)

    # Locks
    async def acquire_lock(self, name: str, ttl: int = 30) -> bool:
        """Acquire a distributed lock with the given TTL."""
        return await self.acquire_lock_with_owner(name, owner="legacy", ttl=ttl)

    async def release_lock(self, name: str) -> None:
        """Release a distributed lock."""
        await self.release_lock_with_owner(name, owner="legacy")

    async def acquire_lock_lease(
        self,
        resource_key: str,
        owner_id: str,
        *,
        ttl_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> LockLeaseResult:
        """Acquire a tokenized lock lease with fencing token (NX + PX)."""
        ttl_value_ms = max(
            250,
            int(
                ttl_ms
                if ttl_ms is not None
                else int(self._ttls.get("lock_lease_ms", 30000)),
            ),
        )
        attempts = max(
            1,
            int(
                max_attempts
                if max_attempts is not None
                else getattr(self.settings, "lock_acquire_max_attempts", 3),
            ),
        )
        min_backoff_ms = max(0, int(getattr(self.settings, "lock_acquire_min_backoff_ms", 20) or 0))
        max_backoff_ms = max(min_backoff_ms, int(getattr(self.settings, "lock_acquire_max_backoff_ms", 200) or min_backoff_ms))
        jitter_ratio = max(0.0, float(getattr(self.settings, "lock_acquire_jitter_ratio", 0.2) or 0.0))

        lock_key = self._key_lock(resource_key)
        fence_key = self._key_fence_counter(resource_key)
        token = uuid4().hex
        lock_payload = {
            "owner": str(owner_id),
            "token": token,
            "fencing": 0,
            "issued_at_ms": int(time.time() * 1000),
        }
        script = """
local lock_key = KEYS[1]
local fence_key = KEYS[2]
local payload_json = ARGV[1]
local ttl_ms = tonumber(ARGV[2])
if redis.call('EXISTS', lock_key) == 1 then
  return cjson.encode({ acquired = false, reason = 'contended' })
end
local ok, payload = pcall(cjson.decode, payload_json)
if not ok or type(payload) ~= 'table' then
  return cjson.encode({ acquired = false, reason = 'invalid_payload' })
end
local fencing = redis.call('INCR', fence_key)
payload['fencing'] = fencing
redis.call('PSETEX', lock_key, ttl_ms, cjson.encode(payload))
return cjson.encode({ acquired = true, fencing = fencing })
"""
        for attempt in range(1, attempts + 1):
            raw = await self._execute(
                "eval",
                script,
                2,
                lock_key,
                fence_key,
                json.dumps(lock_payload, ensure_ascii=False),
                ttl_value_ms,
                retry_profile="lock_renew",
            )
            payload = _parse_hitl_transition_payload(raw, fallback_session_id="")
            acquired = bool(payload.get("acquired", False))
            if acquired:
                fence = _coerce_int(payload.get("fencing"), 0)
                logger.info(
                    "Redis lock lease acquired",
                    lock_key_hash=_hash_key_for_log(lock_key),
                    owner_id=str(owner_id),
                    fencing_token=fence,
                    attempt=attempt,
                )
                return LockLeaseResult(
                    acquired=True,
                    owner_id=str(owner_id),
                    token=token,
                    fencing_token=fence,
                    ttl_ms=ttl_value_ms,
                    reason="acquired",
                )
            if attempt < attempts and max_backoff_ms > 0:
                backoff_ms = min(max_backoff_ms, min_backoff_ms * (2 ** (attempt - 1)) or min_backoff_ms)
                if jitter_ratio > 0:
                    backoff_ms = int(backoff_ms * random.uniform(max(0.0, 1.0 - jitter_ratio), 1.0 + jitter_ratio))
                if backoff_ms > 0:
                    await asyncio.sleep(backoff_ms / 1000.0)
        logger.info(
            "Redis lock lease acquisition contended",
            lock_key_hash=_hash_key_for_log(lock_key),
            owner_id=str(owner_id),
            attempts=attempts,
        )
        return LockLeaseResult(
            acquired=False,
            owner_id=str(owner_id),
            token="",
            fencing_token=0,
            ttl_ms=ttl_value_ms,
            reason="contended",
        )

    async def acquire_lock_with_owner(self, name: str, owner: str, ttl: int = 30) -> bool:
        """Backward-compatible owner lock acquire (seconds-based TTL)."""
        lease = await self.acquire_lock_lease(name, owner, ttl_ms=max(1, int(ttl)) * 1000, max_attempts=1)
        return bool(lease.acquired)

    async def renew_lock_lease(self, resource_key: str, token: str, *, ttl_ms: int) -> bool:
        """Renew a lease only when token matches the lock owner payload."""
        lock_key = self._key_lock(resource_key)
        script = """
local lock_key = KEYS[1]
local token = ARGV[1]
local ttl_ms = tonumber(ARGV[2])
local current = redis.call('GET', lock_key)
if not current then
  return 0
end
local ok, payload = pcall(cjson.decode, current)
if not ok or type(payload) ~= 'table' then
  return 0
end
if tostring(payload['token'] or '') ~= token then
  return 0
end
redis.call('PSETEX', lock_key, ttl_ms, current)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            lock_key,
            str(token),
            max(250, int(ttl_ms)),
            retry_profile="lock_renew",
        )
        if not bool(result):
            logger.warning(
                "Redis lock lease renewal rejected",
                lock_key_hash=_hash_key_for_log(lock_key),
            )
        return bool(result)

    async def renew_lock(self, name: str, owner: str, ttl: int = 30, *, token: str | None = None) -> bool:
        """Renew lock TTL by token (preferred) or owner legacy value."""
        lock_key = self._key_lock(name)
        ttl_ms = max(1, int(ttl)) * 1000
        if token:
            return await self.renew_lock_lease(name, str(token), ttl_ms=ttl_ms)
        script = """
local lock_key = KEYS[1]
local owner = ARGV[1]
local ttl_ms = tonumber(ARGV[2])
local current = redis.call('GET', lock_key)
if not current then
  return 0
end
if string.sub(current, 1, 1) == '{' then
  local ok, payload = pcall(cjson.decode, current)
  if not ok or type(payload) ~= 'table' then
    return 0
  end
  if tostring(payload['owner'] or '') ~= owner then
    return 0
  end
  redis.call('PSETEX', lock_key, ttl_ms, current)
  return 1
end
if current ~= owner then
  return 0
end
redis.call('PSETEX', lock_key, ttl_ms, owner)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            lock_key,
            str(owner),
            max(250, int(ttl_ms)),
            retry_profile="lock_renew",
        )
        return bool(result)

    async def release_lock_lease(self, resource_key: str, token: str) -> bool:
        """Release lock only when token matches current lease token."""
        lock_key = self._key_lock(resource_key)
        script = """
local lock_key = KEYS[1]
local token = ARGV[1]
local current = redis.call('GET', lock_key)
if not current then
  return 1
end
local ok, payload = pcall(cjson.decode, current)
if not ok or type(payload) ~= 'table' then
  return 0
end
if tostring(payload['token'] or '') ~= token then
  return 0
end
redis.call('DEL', lock_key)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            lock_key,
            str(token),
            retry_profile="lock_renew",
        )
        if not bool(result):
            logger.warning(
                "Redis lock lease release rejected",
                lock_key_hash=_hash_key_for_log(lock_key),
            )
        return bool(result)

    async def release_lock_with_owner(self, name: str, owner: str, *, token: str | None = None) -> bool:
        """Release lock by token (preferred) with owner compatibility fallback."""
        if token:
            return await self.release_lock_lease(name, str(token))
        lock_key = self._key_lock(name)
        script = """
local lock_key = KEYS[1]
local owner = ARGV[1]
local current = redis.call('GET', lock_key)
if not current then
  return 1
end
if string.sub(current, 1, 1) == '{' then
  local ok, payload = pcall(cjson.decode, current)
  if not ok or type(payload) ~= 'table' then
    return 0
  end
  if tostring(payload['owner'] or '') ~= owner then
    return 0
  end
  redis.call('DEL', lock_key)
  return 1
end
if current ~= owner then
  return 0
end
redis.call('DEL', lock_key)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            lock_key,
            str(owner),
            retry_profile="lock_renew",
        )
        return bool(result)

    # Idempotency
    async def idempotency_get(self, key: str) -> dict[str, Any] | None:
        """Fetch idempotency record by key."""
        redis_key = self._prefix("idempotency", key)
        data = await self._execute("get", redis_key)
        if not data:
            return None
        payload = _safe_json_loads(data, key=redis_key)
        return payload if isinstance(payload, dict) else None

    async def idempotency_set_if_absent(
        self,
        key: str,
        record: dict[str, Any],
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Set idempotency record only when absent (SET NX EX)."""
        redis_key = self._prefix("idempotency", key)
        payload = json.dumps(record, ensure_ascii=False)
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl("idempotency", 3600)
        result = await self._execute(
            "set",
            redis_key,
            payload,
            nx=True,
            ex=max(1, int(ttl)),
        )
        return bool(result)

    async def idempotency_compare_and_set(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: str,
        record: dict[str, Any],
        ttl_seconds: int | None = None,
    ) -> bool:
        """Atomically replace idempotency record when owner/state match."""
        redis_key = self._prefix("idempotency", key)
        payload = json.dumps(record, ensure_ascii=False)
        ttl = ttl_seconds if ttl_seconds is not None else self._ttl("idempotency", 3600)
        script = """
local key = KEYS[1]
local expected_owner = ARGV[1]
local expected_state = ARGV[2]
local payload = ARGV[3]
local ttl = tonumber(ARGV[4])
local current = redis.call('GET', key)
if not current then
  return 0
end
local ok, parsed = pcall(cjson.decode, current)
if not ok then
  return 0
end
if parsed.owner ~= expected_owner or parsed.state ~= expected_state then
  return 0
end
redis.call('SET', key, payload, 'EX', ttl)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            redis_key,
            expected_owner,
            expected_state,
            payload,
            max(1, int(ttl)),
        )
        return bool(result)

    async def idempotency_release_if_matches(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: str,
    ) -> bool:
        """Atomically delete idempotency record when owner/state match."""
        redis_key = self._prefix("idempotency", key)
        script = """
local key = KEYS[1]
local expected_owner = ARGV[1]
local expected_state = ARGV[2]
local current = redis.call('GET', key)
if not current then
  return 1
end
local ok, parsed = pcall(cjson.decode, current)
if not ok then
  return 0
end
if parsed.owner ~= expected_owner or parsed.state ~= expected_state then
  return 0
end
redis.call('DEL', key)
return 1
"""
        result = await self._execute(
            "eval",
            script,
            1,
            redis_key,
            expected_owner,
            expected_state,
        )
        return bool(result)

    async def hitl_pending_add(self, session_id: str, expires_at: float | None = None) -> None:
        """Add session to HITL pending indexes."""
        sid = str(session_id)
        await self._execute("sadd", self._key_hitl_pending_set(), sid)
        if expires_at is not None:
            await self._execute("zadd", self._key_hitl_pending_zset(), {sid: float(expires_at)})

    async def hitl_pending_remove(self, session_id: str) -> None:
        """Remove session from HITL pending indexes."""
        sid = str(session_id)
        for pending_set_key in self._iter_hitl_pending_set_keys():
            await self._execute("srem", pending_set_key, sid)
        for pending_zset_key in self._iter_hitl_pending_zset_keys():
            await self._execute("zrem", pending_zset_key, sid)

    async def hitl_pending_smembers(self) -> list[str]:
        """Return all session IDs in HITL pending set."""
        merged: set[str] = set()
        for pending_set_key in self._iter_hitl_pending_set_keys():
            members = await self._execute("smembers", pending_set_key)
            if members:
                merged.update(str(item) for item in members)
        return sorted(merged)

    async def hitl_pending_due(self, now_ts: float, limit: int = 100) -> list[str]:
        """Return due pending session IDs from zset without full set scan."""
        safe_limit = max(1, int(limit))
        for pending_zset_key in self._iter_hitl_pending_zset_keys():
            members = await self._execute(
                "zrangebyscore",
                pending_zset_key,
                "-inf",
                float(now_ts),
                start=0,
                num=safe_limit,
            )
            if members:
                return [str(item) for item in members][:safe_limit]

        # Legacy fallback: backfill zset from set-backed sessions.
        fallback_members = await self.hitl_pending_smembers()
        if not fallback_members:
            return []
        due: list[tuple[float, str]] = []
        for session_id in fallback_members:
            hitl_state = await self.get_session_state(f"hitl:{session_id}")
            if not isinstance(hitl_state, dict):
                continue
            status = str(hitl_state.get("status") or "").strip().lower()
            if status != "pending":
                continue
            expires_at = hitl_state.get("expires_at")
            if expires_at is None:
                created_at_str = hitl_state.get("created_at")
                request = hitl_state.get("request") or {}
                timeout_seconds = int(request.get("timeout_seconds") or 300)
                if isinstance(created_at_str, str) and created_at_str:
                    try:
                        created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                        expires_at = created_at.timestamp() + timeout_seconds
                    except (TypeError, ValueError):
                        expires_at = None
            if expires_at is None:
                continue
            expiry = float(expires_at)
            await self._execute("zadd", self._key_hitl_pending_zset(), {str(session_id): expiry})
            if expiry <= float(now_ts):
                due.append((expiry, str(session_id)))
        due.sort(key=lambda item: (item[0], item[1]))
        return [session_id for _, session_id in due[:safe_limit]]

    async def hitl_pending_count(self) -> int:
        """Count pending sessions using zset-first strategy."""
        for pending_zset_key in self._iter_hitl_pending_zset_keys():
            count = await self._execute("zcard", pending_zset_key)
            try:
                numeric = int(count or 0)
            except (TypeError, ValueError):
                numeric = 0
            if numeric > 0:
                return numeric

        for pending_set_key in self._iter_hitl_pending_set_keys():
            scount = await self._execute("scard", pending_set_key)
            try:
                numeric = int(scount or 0)
            except (TypeError, ValueError):
                numeric = 0
            if numeric > 0:
                return numeric
        return 0

    async def hitl_pending_latest(self, limit: int = 1) -> list[str]:
        """Return latest pending sessions deterministically (newest expiry first)."""
        safe_limit = max(1, int(limit))
        for pending_zset_key in self._iter_hitl_pending_zset_keys():
            members = await self._execute(
                "zrevrange",
                pending_zset_key,
                0,
                safe_limit - 1,
            )
            if members:
                return [str(item) for item in members][:safe_limit]
        legacy = await self.hitl_pending_smembers()
        legacy.sort(reverse=True)
        return legacy[:safe_limit]

    async def hitl_expire_if_pending(
        self,
        session_id: str,
        now_ts: float,
        *,
        transition_id: str | None = None,
        fencing_token: int | None = None,
        expected_request_id: str | None = None,
    ) -> dict[str, Any]:
        """Atomically transition HITL state from pending to expired.

        Includes transition-id dedupe, optimistic version bump and optional fencing checks.
        """
        sid = str(session_id)
        session_key = self._prefix("session", f"hitl:{sid}")
        ttl = self._ttl("session_state", 86400)
        transition = _normalize_transition_id(transition_id)
        fencing_value = max(0, int(fencing_token or 0))
        script = """
local session_key = KEYS[1]
local pending_set = KEYS[2]
local pending_zset = KEYS[3]
local session_id = ARGV[1]
local now_ts = tonumber(ARGV[2])
local ttl = tonumber(ARGV[3])
local transition_id = ARGV[4]
local fencing_token = tonumber(ARGV[5])
local expected_request_id = ARGV[7]

local current = redis.call('GET', session_key)
if not current then
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'missing',
    previous_state = '',
    new_state = ''
  })
end

local ok, state = pcall(cjson.decode, current)
if not ok or type(state) ~= 'table' then
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'invalid_state',
    previous_state = '',
    new_state = ''
  })
end

local previous = tostring(state['status'] or '')
local decision_state = tostring(state['decision_state'] or '')
local request_id = ''
if type(state['request']) == 'table' and state['request']['request_id'] ~= nil then
  request_id = tostring(state['request']['request_id'])
end
if expected_request_id ~= '' and request_id ~= expected_request_id then
  return cjson.encode({changed = false, session_id = session_id, reason = 'request_id_mismatch', previous_state = previous, new_state = previous})
end
local trace_id = tostring(state['trace_id'] or '')
local step_id = tostring(state['step_id'] or '')
local call_id = tostring(state['call_id'] or '')
local version = tonumber(state['version'] or 0)
local current_fencing = tonumber(state['fencing_token'] or 0)
local last_transition_id = tostring(state['last_transition_id'] or '')

if transition_id ~= '' and last_transition_id ~= '' and transition_id == last_transition_id then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'transition_duplicate',
    previous_state = previous,
    new_state = previous,
    trace_id = trace_id,
    request_id = request_id,
    step_id = step_id,
    call_id = call_id,
    version = version
  })
end

if fencing_token > 0 and current_fencing > 0 and fencing_token < current_fencing then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'stale_fencing',
    previous_state = previous,
    new_state = previous,
    trace_id = trace_id,
    request_id = request_id,
    step_id = step_id,
    call_id = call_id,
    version = version
  })
end

if previous ~= 'pending' or (decision_state ~= '' and decision_state ~= 'waiting') then
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'already_resolved',
    previous_state = previous,
    new_state = previous,
    trace_id = trace_id,
    request_id = request_id,
    step_id = step_id,
    call_id = call_id,
    version = version
  })
end

local current_expiry = tonumber(state['expires_at'] or 0)
if current_expiry and current_expiry > now_ts then
  return cjson.encode({changed = false, session_id = session_id, reason = 'not_due', previous_state = previous, new_state = previous})
end
state['status'] = 'expired'
state['decision_state'] = 'expired'
state['expired_at'] = now_ts
state['version'] = version + 1
state['last_transition_id'] = transition_id
if transition_id ~= '' then
  state['terminal_transition_id'] = transition_id
end
if fencing_token > 0 then
  state['fencing_token'] = fencing_token
end
if state['response'] == nil then
  state['response'] = { status = 'timeout' }
end
local encoded = cjson.encode(state)
redis.call('SETEX', session_key, ttl, encoded)
redis.call('SREM', pending_set, session_id)
redis.call('ZREM', pending_zset, session_id)
return cjson.encode({
  changed = true,
  session_id = session_id,
  reason = 'expired',
  previous_state = previous,
  new_state = 'expired',
  trace_id = trace_id,
  request_id = request_id,
  step_id = step_id,
  call_id = call_id,
  version = version + 1,
  transition_id = transition_id,
  fencing_token = fencing_token
})
"""
        raw = await self._execute(
            "eval",
            script,
            3,
            session_key,
            self._key_hitl_pending_set(),
            self._key_hitl_pending_zset(),
            sid,
            float(now_ts),
            max(1, int(ttl)),
            transition,
            fencing_value,
            time.time(),
            str(expected_request_id or ""),
        )
        payload = _parse_hitl_transition_payload(raw, fallback_session_id=sid)
        payload.setdefault("session_id", sid)
        payload["changed"] = bool(payload.get("changed", False))
        if bool(getattr(self.settings, "hitl_pending_legacy_fallback", False)):
            await self._cleanup_hitl_pending_legacy_aliases(sid)
        return payload

    async def hitl_respond_if_waiting(
        self,
        session_id: str,
        request_id: str | None,
        response: dict[str, Any],
        responded_at: str,
        *,
        transition_id: str | None = None,
        fencing_token: int | None = None,
    ) -> dict[str, Any]:
        """Atomically persist a HITL response only while request is waiting."""
        sid = str(session_id)
        incoming_request_id = str(request_id or "")
        payload = json.dumps(response, ensure_ascii=False)
        session_key = self._prefix("session", f"hitl:{sid}")
        ttl = self._ttl("session_state", 86400)
        transition = _normalize_transition_id(transition_id)
        fencing_value = max(0, int(fencing_token or 0))
        script = """
local session_key = KEYS[1]
local pending_set = KEYS[2]
local pending_zset = KEYS[3]
local session_id = ARGV[1]
local request_id = ARGV[2]
local response_json = ARGV[3]
local responded_at = ARGV[4]
local ttl = tonumber(ARGV[5])
local transition_id = ARGV[6]
local fencing_token = tonumber(ARGV[7])
local now_ts = tonumber(ARGV[8])

local current = redis.call('GET', session_key)
if not current then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'missing',
    previous_state = '',
    new_state = ''
  })
end

local ok, state = pcall(cjson.decode, current)
if not ok or type(state) ~= 'table' then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'invalid_state',
    previous_state = '',
    new_state = ''
  })
end

local previous = tostring(state['status'] or '')
local version = tonumber(state['version'] or 0)
local current_fencing = tonumber(state['fencing_token'] or 0)
local last_transition_id = tostring(state['last_transition_id'] or '')
if previous ~= 'pending' then
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'already_resolved',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

local expires_at = tonumber(state['expires_at'] or 0)
if expires_at > 0 and now_ts >= expires_at then
  state['status'] = 'expired'
  state['decision_state'] = 'expired'
  state['expired_at'] = now_ts
  state['version'] = version + 1
  state['last_transition_id'] = transition_id
  redis.call('SETEX', session_key, ttl, cjson.encode(state))
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'expired',
    previous_state = previous,
    new_state = 'expired',
    version = version + 1
  })
end

if transition_id ~= '' and last_transition_id ~= '' and transition_id == last_transition_id then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'transition_duplicate',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

if fencing_token > 0 and current_fencing > 0 and fencing_token < current_fencing then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'stale_fencing',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

local current_decision = tostring(state['decision_state'] or 'waiting')
if current_decision ~= 'waiting' then
  redis.call('SREM', pending_set, session_id)
  redis.call('ZREM', pending_zset, session_id)
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'non_waiting',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

local expected_request_id = ''
if type(state['request']) == 'table' and state['request']['request_id'] ~= nil then
  expected_request_id = tostring(state['request']['request_id'])
end
if expected_request_id ~= '' and request_id ~= expected_request_id then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'request_id_mismatch',
    previous_state = previous,
    new_state = previous,
    expected_request_id = expected_request_id,
    incoming_request_id = request_id,
    version = version
  })
end

local ok_response, parsed_response = pcall(cjson.decode, response_json)
if not ok_response or type(parsed_response) ~= 'table' then
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'invalid_response',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

local action = tostring(parsed_response['action'] or '')
local decision_state = ''
if action == 'approve' or action == 'correct' or action == 'completed' then
  decision_state = 'approved'
elseif action == 'reject' then
  decision_state = 'rejected'
elseif action == 'cancel' then
  decision_state = 'cancelled'
else
  return cjson.encode({
    changed = false,
    session_id = session_id,
    reason = 'unsupported_action',
    previous_state = previous,
    new_state = previous,
    version = version
  })
end

state['status'] = 'responded'
state['decision_state'] = decision_state
state['response'] = parsed_response
state['responded_at'] = responded_at
state['version'] = version + 1
state['last_transition_id'] = transition_id
if fencing_token > 0 then
  state['fencing_token'] = fencing_token
end

local encoded = cjson.encode(state)
redis.call('SETEX', session_key, ttl, encoded)
redis.call('SREM', pending_set, session_id)
redis.call('ZREM', pending_zset, session_id)
return cjson.encode({
  changed = true,
  session_id = session_id,
  reason = 'responded',
  previous_state = previous,
  new_state = 'responded',
  decision_state = decision_state,
  expected_request_id = expected_request_id,
  version = version + 1,
  transition_id = transition_id,
  fencing_token = fencing_token
})
"""
        raw = await self._execute(
            "eval",
            script,
            3,
            session_key,
            self._key_hitl_pending_set(),
            self._key_hitl_pending_zset(),
            sid,
            incoming_request_id,
            payload,
            str(responded_at),
            max(1, int(ttl)),
            transition,
            fencing_value,
            time.time(),
        )
        parsed = _parse_hitl_transition_payload(raw, fallback_session_id=sid)
        parsed.setdefault("session_id", sid)
        parsed["changed"] = bool(parsed.get("changed", False))
        if bool(getattr(self.settings, "hitl_pending_legacy_fallback", False)):
            await self._cleanup_hitl_pending_legacy_aliases(sid)
        return parsed

    async def consume_scoped_action_approval(
        self, session_id: str, request_id: str, owner_id: str, binding: dict[str, str],
    ) -> bool:
        """Burn exactly one unexpired approved challenge atomically in Redis."""
        if not session_id or not request_id or not owner_id or not binding:
            return False
        script = """
local raw_task = redis.call('GET', KEYS[1])
local raw_hitl = redis.call('GET', KEYS[2])
if not raw_task or not raw_hitl then return 0 end
local ok_task, task = pcall(cjson.decode, raw_task)
local ok_hitl, record = pcall(cjson.decode, raw_hitl)
local ok_binding, binding = pcall(cjson.decode, ARGV[3])
if not ok_task or type(task) ~= 'table' or not ok_hitl or type(record) ~= 'table' or not ok_binding or type(binding) ~= 'table' then return 0 end
if tostring(task['owner_id'] or task['user_id'] or '') ~= ARGV[2] or record['owner_id'] ~= ARGV[2] then return 0 end
if record['status'] ~= 'responded' or record['decision_state'] ~= 'approved' or record['scoped_action_consumed'] ~= nil then return 0 end
local request = record['request']
local response = record['response']
if type(request) ~= 'table' or type(response) ~= 'table' or request['request_id'] ~= ARGV[1] or response['request_id'] ~= ARGV[1] or request['reason'] ~= 'scoped_web_action_review' or response['action'] ~= 'approve' then return 0 end
local context = request['context']
if type(context) ~= 'table' then return 0 end
local persisted = context['scoped_action_binding']
if type(persisted) ~= 'table' then return 0 end
for key, value in pairs(binding) do if persisted[key] ~= value then return 0 end end
for key, value in pairs(persisted) do if binding[key] ~= value then return 0 end end
if binding['owner_id'] ~= ARGV[2] or binding['session_id'] ~= ARGV[4] or context['step_id'] ~= binding['step_id'] or context['capability'] ~= binding['capability'] then return 0 end
if binding['review_preview_id'] ~= nil and response['scoped_preview_verified'] ~= binding['review_preview_id'] then return 0 end
local now = redis.call('TIME')
local now_ts = tonumber(now[1]) + tonumber(now[2]) / 1000000
local expires_at = record['expires_at']
if type(expires_at) ~= 'number' or expires_at ~= expires_at or expires_at == math.huge or expires_at <= now_ts then return 0 end
record['scoped_action_consumed'] = request['request_id']
record['scoped_action_consumed_at'] = now_ts
record['version'] = tonumber(record['version'] or 0) + 1
redis.call('SETEX', KEYS[2], tonumber(ARGV[5]), cjson.encode(record))
return 1
"""
        raw = await self._execute(
            "eval", script, 2, self._prefix("session", session_id), self._prefix("session", f"hitl:{session_id}"),
            request_id, owner_id, json.dumps(binding, ensure_ascii=False), session_id,
            max(1, int(self._ttl("session_state", 86400))),
        )
        return raw == 1

    async def apply_transition_cas(
        self,
        session_id: str,
        *,
        expected_state: str,
        expected_version: int | None = None,
        transition_id: str | None = None,
        fencing_token: int | None = None,
        mutation: dict[str, Any] | None = None,
    ) -> TransitionOutcome:
        """Apply a state mutation with expected-state/version CAS and dedupe."""
        sid = str(session_id)
        key = self._prefix("session", sid)
        expected = str(expected_state or "").strip().lower()
        transition = _normalize_transition_id(transition_id)
        mutation_json = json.dumps(mutation or {}, ensure_ascii=False)
        script = """
local key = KEYS[1]
local expected_state = ARGV[1]
local expected_version = tonumber(ARGV[2])
local transition_id = ARGV[3]
local fencing_token = tonumber(ARGV[4])
local mutation_json = ARGV[5]
local ttl = tonumber(ARGV[6])

local current = redis.call('GET', key)
if not current then
  return cjson.encode({ applied = false, reason = 'missing' })
end
local ok, state = pcall(cjson.decode, current)
if not ok or type(state) ~= 'table' then
  return cjson.encode({ applied = false, reason = 'invalid_state' })
end
local current_state = tostring(state['status'] or '')
local version = tonumber(state['version'] or 0)
local current_fencing = tonumber(state['fencing_token'] or 0)
local last_transition_id = tostring(state['last_transition_id'] or '')

if expected_state ~= '' and string.lower(current_state) ~= expected_state then
  return cjson.encode({
    applied = false,
    reason = 'state_mismatch',
    previous_state = current_state,
    new_state = current_state,
    version = version
  })
end
if expected_version >= 0 and version ~= expected_version then
  return cjson.encode({
    applied = false,
    reason = 'version_mismatch',
    previous_state = current_state,
    new_state = current_state,
    version = version
  })
end
if transition_id ~= '' and last_transition_id ~= '' and transition_id == last_transition_id then
  return cjson.encode({
    applied = false,
    reason = 'transition_duplicate',
    previous_state = current_state,
    new_state = current_state,
    version = version,
    transition_id = transition_id
  })
end
if fencing_token > 0 and current_fencing > 0 and fencing_token < current_fencing then
  return cjson.encode({
    applied = false,
    reason = 'stale_fencing',
    previous_state = current_state,
    new_state = current_state,
    version = version,
    transition_id = transition_id
  })
end

local ok_mutation, patch = pcall(cjson.decode, mutation_json)
if not ok_mutation or type(patch) ~= 'table' then
  patch = {}
end
for k, v in pairs(patch) do
  state[k] = v
end
state['version'] = version + 1
state['last_transition_id'] = transition_id
if fencing_token > 0 then
  state['fencing_token'] = fencing_token
end
redis.call('SETEX', key, ttl, cjson.encode(state))
return cjson.encode({
  applied = true,
  reason = 'applied',
  previous_state = current_state,
  new_state = tostring(state['status'] or current_state),
  version = version + 1,
  transition_id = transition_id,
  fencing_token = tonumber(state['fencing_token'] or 0)
})
"""
        raw = await self._execute(
            "eval",
            script,
            1,
            key,
            expected,
            int(expected_version if expected_version is not None else -1),
            transition,
            max(0, int(fencing_token or 0)),
            mutation_json,
            max(1, int(self._ttl("session_state", 86400))),
        )
        payload = _parse_hitl_transition_payload(raw, fallback_session_id=sid)
        return TransitionOutcome(
            applied=bool(payload.get("applied", False)),
            reason=str(payload.get("reason") or ""),
            previous_state=str(payload.get("previous_state") or ""),
            new_state=str(payload.get("new_state") or ""),
            version=_coerce_int(payload.get("version"), 0),
            transition_id=str(payload.get("transition_id") or transition),
            fencing_token=_coerce_int(payload.get("fencing_token"), 0),
        )

    async def hitl_recovery_sweep(
        self,
        *,
        now_ts: float,
        limit: int = 200,
    ) -> dict[str, int]:
        """Bounded consistency sweep for stale HITL pending indexes."""
        scanned = 0
        quarantined = 0
        safe_limit = max(1, int(limit))
        due_or_recent = await self._execute(
            "zrange",
            self._key_hitl_pending_zset(),
            0,
            safe_limit - 1,
        )
        candidate_ids = [str(item) for item in (due_or_recent or [])][:safe_limit]
        if not candidate_ids:
            candidate_ids = [str(item) for item in (await self.hitl_pending_smembers())[:safe_limit]]
        for sid in candidate_ids:
            scanned += 1
            state = await self.get_session_state(f"hitl:{sid}")
            if not isinstance(state, dict):
                await self.hitl_pending_remove(sid)
                quarantined += 1
                continue
            status = str(state.get("status") or "").strip().lower()
            expires_at = state.get("expires_at")
            if status != "pending":
                await self.hitl_pending_remove(sid)
                quarantined += 1
                continue
            if expires_at is not None:
                try:
                    await self._execute("zadd", self._key_hitl_pending_zset(), {sid: float(expires_at)})
                except Exception:  # noqa: BLE001
                    logger.warning("Failed to normalize HITL pending expiry score", session_id=sid)
        return {"scanned": scanned, "quarantined": quarantined, "limit": safe_limit, "now_ts": int(now_ts)}


class InMemoryStateStore:
    """Drop-in async state store used when Redis is unavailable."""

    def __init__(self) -> None:
        self.settings = get_settings().redis
        self._ttls = dict(self.settings.ttl_defaults or {})
        self._ttls.setdefault("lock_lease_ms", 30000)
        self._sessions: dict[str, dict[str, Any]] = {}
        self._memory: dict[str, list[dict[str, Any]]] = {}
        self._cache: dict[str, tuple[Any, float | None]] = {}
        self._flags: dict[str, tuple[bool, float | None]] = {}
        self._locks: dict[str, dict[str, Any]] = {}
        self._lock_fence_counters: dict[str, int] = {}
        self._hitl_pending: set[str] = set()
        self._hitl_pending_by_expiry: dict[str, float] = {}
        self._idempotency: dict[str, tuple[dict[str, Any], float | None]] = {}
        self._ordered_retry_markers: dict[str, float] = {}
        self._ordered_retry_queues: dict[str, list[str]] = {}
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        """No-op for in-memory backend."""
        return

    async def disconnect(self) -> None:
        """No-op for in-memory backend."""
        return

    async def get_server_time(self) -> float:
        """Return local wall clock for in-memory backend."""
        return time.time()

    async def set_session_state(self, session_id: str, state: dict[str, Any]) -> None:
        async with self._lock:
            self._sessions[session_id] = _deep_copy(state)

    async def get_session_state(self, session_id: str) -> dict[str, Any] | None:
        async with self._lock:
            state = self._sessions.get(session_id)
            return _deep_copy(state) if state is not None else None

    async def push_to_memory(
        self,
        session_id: str,
        item: dict[str, Any],
        max_items: int = 100,
    ) -> None:
        async with self._lock:
            bucket = self._memory.setdefault(session_id, [])
            bucket.insert(0, _deep_copy(item))
            del bucket[max_items:]

    async def get_memory(self, session_id: str, limit: int = 10) -> list[dict[str, Any]]:
        async with self._lock:
            bucket = self._memory.get(session_id, [])
            return _deep_copy(bucket[: max(limit, 0)])

    async def clear_memory(self, session_id: str) -> None:
        async with self._lock:
            self._memory.pop(session_id, None)

    async def cache_set(
        self,
        key: str,
        value: dict[str, Any] | list[Any] | str | float | bool | None,  # noqa: FBT001
        ttl: int | None = None,
    ) -> None:
        expires_at = time.monotonic() + ttl if ttl and ttl > 0 else None
        async with self._lock:
            self._cache[key] = (_deep_copy(value), expires_at)

    async def cache_get(self, key: str) -> dict[str, Any] | list[Any] | str | int | float | None:
        async with self._lock:
            payload = self._cache.get(key)
            if payload is None:
                return None
            value, expires_at = payload
            if expires_at is not None and time.monotonic() > expires_at:
                self._cache.pop(key, None)
                return None
            return _deep_copy(value)

    async def reserve_rate_limit(self, key: str, *, limit: int, window_seconds: int, cost: int) -> tuple[bool, int, float]:
        """Same atomic quota contract for the isolated in-memory backend."""
        _validate_rate_reservation(limit, window_seconds, cost)
        async with self._lock:
            now, monotonic = time.time(), time.monotonic()
            count, start = 0, now
            payload = self._cache.get(key)
            if payload is not None and (payload[1] is None or monotonic < payload[1]):
                value = payload[0]
                if (not isinstance(value, dict) or type(value.get("count")) is not int
                        or value["count"] < 0 or type(value.get("window_start")) not in (int, float)
                        or not math.isfinite(value["window_start"]) or not 0 < value["window_start"] <= now):
                    raise ValueError("invalid_rate_limit_state")
                if now - value["window_start"] < window_seconds:
                    count, start = value["count"], value["window_start"]
            reset = start + window_seconds
            if count + cost > limit:
                return False, max(0, limit - count), reset
            count += cost
            self._cache[key] = ({"count": count, "window_start": start}, monotonic + reset - now)
            return True, limit - count, reset

    async def cache_delete(self, key: str) -> None:
        async with self._lock:
            self._cache.pop(key, None)

    async def set_flag(
        self,
        name: str,
        *,
        value: bool = True,
        ttl: int | None = None,
    ) -> None:
        expires_at = time.monotonic() + ttl if ttl and ttl > 0 else None
        async with self._lock:
            self._flags[name] = (value, expires_at)

    async def get_flag(self, name: str) -> bool:
        async with self._lock:
            payload = self._flags.get(name)
            if payload is None:
                return False
            value, expires_at = payload
            if expires_at is not None and time.monotonic() > expires_at:
                self._flags.pop(name, None)
                return False
            return value

    async def mark_order_key_in_retry(self, order_key: str, *, ttl_seconds: int) -> None:
        ttl = max(30, int(ttl_seconds))
        async with self._lock:
            self._ordered_retry_markers[str(order_key)] = time.monotonic() + ttl

    async def is_order_key_in_retry(self, order_key: str) -> bool:
        key = str(order_key)
        now = time.monotonic()
        async with self._lock:
            expires_at = self._ordered_retry_markers.get(key)
            if expires_at is None:
                return False
            if expires_at <= now:
                self._ordered_retry_markers.pop(key, None)
                return False
            return True

    async def append_order_key_pending_event(
        self,
        order_key: str,
        event_id: str,
        *,
        max_items: int = 256,
    ) -> None:
        safe_max = max(1, int(max_items))
        key = str(order_key)
        async with self._lock:
            queue = self._ordered_retry_queues.setdefault(key, [])
            queue.append(str(event_id))
            if len(queue) > safe_max:
                del queue[:-safe_max]

    async def remove_order_key_pending_event(self, order_key: str, event_id: str) -> None:
        key = str(order_key)
        target = str(event_id)
        async with self._lock:
            queue = self._ordered_retry_queues.get(key, [])
            if not queue:
                return
            removed = False
            next_queue: list[str] = []
            for item in queue:
                if not removed and item == target:
                    removed = True
                    continue
                next_queue.append(item)
            if next_queue:
                self._ordered_retry_queues[key] = next_queue
            else:
                self._ordered_retry_queues.pop(key, None)

    async def order_key_pending_count(self, order_key: str) -> int:
        key = str(order_key)
        async with self._lock:
            return len(self._ordered_retry_queues.get(key, []))

    async def drain_order_key_pending(self, order_key: str, *, limit: int = 256) -> list[str]:
        key = str(order_key)
        safe_limit = max(1, int(limit))
        async with self._lock:
            queue = self._ordered_retry_queues.get(key, [])
            if not queue:
                return []
            drained = queue[:safe_limit]
            self._ordered_retry_queues[key] = queue[safe_limit:]
            if not self._ordered_retry_queues[key]:
                self._ordered_retry_queues.pop(key, None)
            return list(drained)

    async def clear_order_key_retry(self, order_key: str) -> None:
        key = str(order_key)
        async with self._lock:
            self._ordered_retry_markers.pop(key, None)
            self._ordered_retry_queues.pop(key, None)

    async def acquire_lock(self, name: str, ttl: int = 30) -> bool:
        return await self.acquire_lock_with_owner(name, owner="legacy", ttl=ttl)

    async def release_lock(self, name: str) -> None:
        await self.release_lock_with_owner(name, owner="legacy")

    async def acquire_lock_lease(
        self,
        resource_key: str,
        owner_id: str,
        *,
        ttl_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> LockLeaseResult:
        """Acquire in-memory lease with fencing token for deterministic tests."""
        attempts = max(1, int(max_attempts or getattr(self.settings, "lock_acquire_max_attempts", 1) or 1))
        ttl_value_ms = max(250, int(ttl_ms or self._ttls.get("lock_lease_ms", 30000)))
        for attempt in range(1, attempts + 1):
            now = time.monotonic()
            async with self._lock:
                payload = self._locks.get(resource_key)
                if payload is not None and float(payload.get("expires_at", 0.0)) > now:
                    pass
                else:
                    token = uuid4().hex
                    fence = int(self._lock_fence_counters.get(resource_key, 0)) + 1
                    self._lock_fence_counters[resource_key] = fence
                    self._locks[resource_key] = {
                        "owner": str(owner_id),
                        "token": token,
                        "fencing": fence,
                        "expires_at": now + (ttl_value_ms / 1000.0),
                    }
                    return LockLeaseResult(
                        acquired=True,
                        owner_id=str(owner_id),
                        token=token,
                        fencing_token=fence,
                        ttl_ms=ttl_value_ms,
                        reason="acquired",
                    )
            if attempt < attempts:
                await asyncio.sleep(0)
        return LockLeaseResult(
            acquired=False,
            owner_id=str(owner_id),
            token="",
            fencing_token=0,
            ttl_ms=ttl_value_ms,
            reason="contended",
        )

    async def acquire_lock_with_owner(self, name: str, owner: str, ttl: int = 30) -> bool:
        lease = await self.acquire_lock_lease(name, owner, ttl_ms=max(1, int(ttl)) * 1000, max_attempts=1)
        return bool(lease.acquired)

    async def renew_lock_lease(self, resource_key: str, token: str, *, ttl_ms: int) -> bool:
        now = time.monotonic()
        async with self._lock:
            payload = self._locks.get(resource_key)
            if not payload:
                return False
            if float(payload.get("expires_at", 0.0)) <= now:
                self._locks.pop(resource_key, None)
                return False
            if str(payload.get("token") or "") != str(token):
                return False
            payload["expires_at"] = now + (max(250, int(ttl_ms)) / 1000.0)
            return True

    async def renew_lock(self, name: str, owner: str, ttl: int = 30, *, token: str | None = None) -> bool:
        if token:
            return await self.renew_lock_lease(name, token, ttl_ms=max(1, int(ttl)) * 1000)
        now = time.monotonic()
        async with self._lock:
            payload = self._locks.get(name)
            if payload is None:
                return False
            if float(payload.get("expires_at", 0.0)) <= now:
                self._locks.pop(name, None)
                return False
            if str(payload.get("owner") or "") != str(owner):
                return False
            payload["expires_at"] = now + max(1, int(ttl))
            return True

    async def release_lock_lease(self, resource_key: str, token: str) -> bool:
        async with self._lock:
            payload = self._locks.get(resource_key)
            if payload is None:
                return True
            if str(payload.get("token") or "") != str(token):
                return False
            self._locks.pop(resource_key, None)
            return True

    async def release_lock_with_owner(self, name: str, owner: str, *, token: str | None = None) -> bool:
        if token:
            return await self.release_lock_lease(name, token)
        async with self._lock:
            payload = self._locks.get(name)
            if payload is None:
                return True
            if str(payload.get("owner") or "") != str(owner):
                return False
            self._locks.pop(name, None)
            return True

    async def idempotency_get(self, key: str) -> dict[str, Any] | None:
        now = time.monotonic()
        async with self._lock:
            payload = self._idempotency.get(key)
            if payload is None:
                return None
            record, expires_at = payload
            if expires_at is not None and now > expires_at:
                self._idempotency.pop(key, None)
                return None
            return _deep_copy(record)

    async def idempotency_set_if_absent(
        self,
        key: str,
        record: dict[str, Any],
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        now = time.monotonic()
        expires_at = now + max(1, int(ttl_seconds or 3600))
        async with self._lock:
            payload = self._idempotency.get(key)
            if payload is not None:
                _record, current_expiry = payload
                if current_expiry is None or current_expiry > now:
                    return False
            self._idempotency[key] = (_deep_copy(record), expires_at)
            return True

    async def idempotency_compare_and_set(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: str,
        record: dict[str, Any],
        ttl_seconds: int | None = None,
    ) -> bool:
        now = time.monotonic()
        expires_at = now + max(1, int(ttl_seconds or 3600))
        async with self._lock:
            payload = self._idempotency.get(key)
            if payload is None:
                return False
            current_record, current_expiry = payload
            if current_expiry is not None and current_expiry <= now:
                self._idempotency.pop(key, None)
                return False
            owner = str(current_record.get("owner") or "")
            state = str(current_record.get("state") or "")
            if owner != str(expected_owner) or state != str(expected_state):
                return False
            self._idempotency[key] = (_deep_copy(record), expires_at)
            return True

    async def idempotency_release_if_matches(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: str,
    ) -> bool:
        async with self._lock:
            payload = self._idempotency.get(key)
            if payload is None:
                return True
            current_record, _current_expiry = payload
            owner = str(current_record.get("owner") or "")
            state = str(current_record.get("state") or "")
            if owner != str(expected_owner) or state != str(expected_state):
                return False
            self._idempotency.pop(key, None)
            return True

    async def hitl_pending_add(self, session_id: str, expires_at: float | None = None) -> None:
        sid = str(session_id)
        async with self._lock:
            self._hitl_pending.add(sid)
            if expires_at is not None:
                self._hitl_pending_by_expiry[sid] = float(expires_at)

    async def hitl_pending_remove(self, session_id: str) -> None:
        sid = str(session_id)
        async with self._lock:
            self._hitl_pending.discard(sid)
            self._hitl_pending_by_expiry.pop(sid, None)

    async def hitl_pending_smembers(self) -> list[str]:
        async with self._lock:
            return sorted(self._hitl_pending)

    async def hitl_pending_due(self, now_ts: float, limit: int = 100) -> list[str]:
        safe_limit = max(1, int(limit))
        now_value = float(now_ts)
        async with self._lock:
            due: list[tuple[float, str]] = []
            for session_id in list(self._hitl_pending):
                expiry = self._hitl_pending_by_expiry.get(session_id)
                if expiry is None:
                    state = self._sessions.get(f"hitl:{session_id}") or {}
                    if not isinstance(state, dict):
                        continue
                    expires_at = state.get("expires_at")
                    if expires_at is None:
                        continue
                    expiry = float(expires_at)
                    self._hitl_pending_by_expiry[session_id] = expiry
                if expiry <= now_value:
                    due.append((float(expiry), session_id))
            due.sort(key=lambda item: (item[0], item[1]))
            return [session_id for _, session_id in due[:safe_limit]]

    async def hitl_pending_count(self) -> int:
        async with self._lock:
            if self._hitl_pending_by_expiry:
                return len(self._hitl_pending_by_expiry)
            return len(self._hitl_pending)

    async def hitl_pending_latest(self, limit: int = 1) -> list[str]:
        safe_limit = max(1, int(limit))
        async with self._lock:
            if self._hitl_pending_by_expiry:
                ordered = sorted(
                    self._hitl_pending_by_expiry.items(),
                    key=lambda item: (item[1], item[0]),
                    reverse=True,
                )
                return [session_id for session_id, _ in ordered[:safe_limit]]
            ordered_fallback = sorted(self._hitl_pending, reverse=True)
            return ordered_fallback[:safe_limit]

    async def hitl_expire_if_pending(
        self,
        session_id: str,
        now_ts: float,
        *,
        transition_id: str | None = None,
        fencing_token: int | None = None,
        expected_request_id: str | None = None,
    ) -> dict[str, Any]:
        sid = str(session_id)
        key = f"hitl:{sid}"
        now_value = float(now_ts)
        transition = _normalize_transition_id(transition_id)
        incoming_fencing = max(0, int(fencing_token or 0))
        async with self._lock:
            current = self._sessions.get(key)
            if not isinstance(current, dict):
                self._hitl_pending.discard(sid)
                self._hitl_pending_by_expiry.pop(sid, None)
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "missing",
                    "previous_state": "",
                    "new_state": "",
                }
            previous = str(current.get("status") or "")
            request = current.get("request") if isinstance(current.get("request"), dict) else {}
            if expected_request_id and request.get("request_id") != expected_request_id:
                return {"changed": False, "session_id": sid, "reason": "request_id_mismatch",
                        "previous_state": previous, "new_state": previous}
            decision_state = str(current.get("decision_state") or "")
            version = _coerce_int(current.get("version"), 0)
            last_transition_id = str(current.get("last_transition_id") or "")
            current_fencing = _coerce_int(current.get("fencing_token"), 0)
            if transition and last_transition_id and transition == last_transition_id:
                request_dup = current.get("request") if isinstance(current.get("request"), dict) else {}
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "transition_duplicate",
                    "previous_state": previous,
                    "new_state": previous,
                    "trace_id": str(current.get("trace_id") or ""),
                    "request_id": str((request_dup or {}).get("request_id") or ""),
                    "step_id": str(current.get("step_id") or ""),
                    "call_id": str(current.get("call_id") or ""),
                    "version": version,
                }
            if incoming_fencing > 0 and current_fencing > 0 and incoming_fencing < current_fencing:
                request_stale = current.get("request") if isinstance(current.get("request"), dict) else {}
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "stale_fencing",
                    "previous_state": previous,
                    "new_state": previous,
                    "trace_id": str(current.get("trace_id") or ""),
                    "request_id": str((request_stale or {}).get("request_id") or ""),
                    "step_id": str(current.get("step_id") or ""),
                    "call_id": str(current.get("call_id") or ""),
                    "version": version,
                }
            if previous != "pending" or (decision_state and decision_state != "waiting"):
                self._hitl_pending.discard(sid)
                self._hitl_pending_by_expiry.pop(sid, None)
                request = current.get("request") if isinstance(current.get("request"), dict) else {}
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "already_resolved",
                    "previous_state": previous,
                    "new_state": previous,
                    "trace_id": str(current.get("trace_id") or ""),
                    "request_id": str((request or {}).get("request_id") or ""),
                    "step_id": str(current.get("step_id") or ""),
                    "call_id": str(current.get("call_id") or ""),
                    "version": version,
                }

            request = current.get("request") if isinstance(current.get("request"), dict) else {}
            try:
                current_expiry = float(current.get("expires_at") or 0)
            except (TypeError, ValueError):
                current_expiry = 0
            if current_expiry > now_value:
                return {"changed": False, "session_id": sid, "reason": "not_due",
                        "previous_state": previous, "new_state": previous}
            current["status"] = "expired"
            current["decision_state"] = "expired"
            current["expired_at"] = now_value
            current.setdefault("response", {"status": "timeout"})
            current["version"] = version + 1
            current["last_transition_id"] = transition
            if transition:
                current["terminal_transition_id"] = transition
            if incoming_fencing > 0:
                current["fencing_token"] = incoming_fencing
            self._sessions[key] = _deep_copy(current)
            self._hitl_pending.discard(sid)
            self._hitl_pending_by_expiry.pop(sid, None)
            return {
                "changed": True,
                "session_id": sid,
                "reason": "expired",
                "previous_state": previous,
                "new_state": "expired",
                "trace_id": str(current.get("trace_id") or ""),
                "request_id": str((request or {}).get("request_id") or ""),
                "step_id": str(current.get("step_id") or ""),
                "call_id": str(current.get("call_id") or ""),
                "version": version + 1,
                "transition_id": transition,
                "fencing_token": _coerce_int(current.get("fencing_token"), 0),
            }

    async def consume_scoped_action_approval(
        self, session_id: str, request_id: str, owner_id: str, binding: dict[str, str],
    ) -> bool:
        if not session_id or not request_id or not owner_id or not binding:
            return False
        key = f"hitl:{session_id}"
        async with self._lock:
            task = self._sessions.get(session_id)
            record = self._sessions.get(key)
            if not isinstance(task, dict) or not isinstance(record, dict):
                return False
            if str(task.get("owner_id") or task.get("user_id") or "") != owner_id or record.get("owner_id") != owner_id:
                return False
            if record.get("status") != "responded" or record.get("decision_state") != "approved" or "scoped_action_consumed" in record:
                return False
            request = record.get("request")
            response = record.get("response")
            if not isinstance(request, dict) or not isinstance(response, dict):
                return False
            if (request.get("request_id") != request_id or response.get("request_id") != request_id
                    or request.get("reason") != "scoped_web_action_review" or response.get("action") != "approve"):
                return False
            context = request.get("context")
            if (not isinstance(context, dict) or context.get("scoped_action_binding") != binding
                    or binding.get("owner_id") != owner_id or binding.get("session_id") != session_id
                    or context.get("step_id") != binding.get("step_id") or context.get("capability") != binding.get("capability")):
                return False
            preview_id = binding.get("review_preview_id")
            if preview_id is not None and response.get("scoped_preview_verified") != preview_id:
                return False
            now = time.time()
            expiry = record.get("expires_at")
            if type(expiry) not in {int, float} or not math.isfinite(expiry) or expiry <= now:
                return False
            record["scoped_action_consumed"] = request_id
            record["scoped_action_consumed_at"] = now
            record["version"] = _coerce_int(record.get("version"), 0) + 1
            self._sessions[key] = _deep_copy(record)
            return True

    async def apply_transition_cas(
        self,
        session_id: str,
        *,
        expected_state: str,
        expected_version: int | None = None,
        transition_id: str | None = None,
        fencing_token: int | None = None,
        mutation: dict[str, Any] | None = None,
    ) -> TransitionOutcome:
        key = str(session_id)
        expected = str(expected_state or "").strip().lower()
        transition = _normalize_transition_id(transition_id)
        incoming_fencing = max(0, int(fencing_token or 0))
        patch = _deep_copy(mutation or {})
        async with self._lock:
            state = self._sessions.get(key)
            if not isinstance(state, dict):
                return TransitionOutcome(applied=False, reason="missing", transition_id=transition)
            current_state = str(state.get("status") or "")
            version = _coerce_int(state.get("version"), 0)
            if expected and current_state.lower() != expected:
                return TransitionOutcome(
                    applied=False,
                    reason="state_mismatch",
                    previous_state=current_state,
                    new_state=current_state,
                    version=version,
                    transition_id=transition,
                )
            if expected_version is not None and version != int(expected_version):
                return TransitionOutcome(
                    applied=False,
                    reason="version_mismatch",
                    previous_state=current_state,
                    new_state=current_state,
                    version=version,
                    transition_id=transition,
                )
            if transition and transition == str(state.get("last_transition_id") or ""):
                return TransitionOutcome(
                    applied=False,
                    reason="transition_duplicate",
                    previous_state=current_state,
                    new_state=current_state,
                    version=version,
                    transition_id=transition,
                )
            current_fencing = _coerce_int(state.get("fencing_token"), 0)
            if incoming_fencing > 0 and current_fencing > 0 and incoming_fencing < current_fencing:
                return TransitionOutcome(
                    applied=False,
                    reason="stale_fencing",
                    previous_state=current_state,
                    new_state=current_state,
                    version=version,
                    transition_id=transition,
                )
            for field, value in patch.items():
                state[field] = value
            state["version"] = version + 1
            state["last_transition_id"] = transition
            if incoming_fencing > 0:
                state["fencing_token"] = incoming_fencing
            self._sessions[key] = _deep_copy(state)
            return TransitionOutcome(
                applied=True,
                reason="applied",
                previous_state=current_state,
                new_state=str(state.get("status") or current_state),
                version=version + 1,
                transition_id=transition,
                fencing_token=_coerce_int(state.get("fencing_token"), 0),
            )

    async def hitl_recovery_sweep(
        self,
        *,
        now_ts: float,
        limit: int = 200,
    ) -> dict[str, int]:
        safe_limit = max(1, int(limit))
        scanned = 0
        quarantined = 0
        async with self._lock:
            ordered_candidates = sorted(
                self._hitl_pending_by_expiry.items(),
                key=lambda item: (item[1], item[0]),
            )
            candidate_ids = [sid for sid, _ in ordered_candidates[:safe_limit]]
            if not candidate_ids:
                candidate_ids = sorted(self._hitl_pending)[:safe_limit]
            for sid in candidate_ids:
                scanned += 1
                state = self._sessions.get(f"hitl:{sid}")
                if not isinstance(state, dict):
                    self._hitl_pending.discard(sid)
                    self._hitl_pending_by_expiry.pop(sid, None)
                    quarantined += 1
                    continue
                status = str(state.get("status") or "").strip().lower()
                if status != "pending":
                    self._hitl_pending.discard(sid)
                    self._hitl_pending_by_expiry.pop(sid, None)
                    quarantined += 1
                    continue
                expires_at = state.get("expires_at")
                if expires_at is not None:
                    self._hitl_pending_by_expiry[sid] = float(expires_at)
        return {"scanned": scanned, "quarantined": quarantined, "limit": safe_limit, "now_ts": int(now_ts)}

    async def hitl_respond_if_waiting(
        self,
        session_id: str,
        request_id: str | None,
        response: dict[str, Any],
        responded_at: str,
        *,
        transition_id: str | None = None,
        fencing_token: int | None = None,
    ) -> dict[str, Any]:
        sid = str(session_id)
        key = f"hitl:{sid}"
        incoming_request_id = str(request_id or "")
        action = str(response.get("action") or "").strip().lower()
        decision_state = _hitl_decision_state_from_action(action)
        transition = _normalize_transition_id(transition_id)
        incoming_fencing = max(0, int(fencing_token or 0))
        async with self._lock:
            current = self._sessions.get(key)
            if not isinstance(current, dict):
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "missing",
                    "previous_state": "",
                    "new_state": "",
                }
            previous = str(current.get("status") or "")
            version = _coerce_int(current.get("version"), 0)
            last_transition_id = str(current.get("last_transition_id") or "")
            current_fencing = _coerce_int(current.get("fencing_token"), 0)
            if previous != "pending":
                self._hitl_pending.discard(sid)
                self._hitl_pending_by_expiry.pop(sid, None)
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "already_resolved",
                    "previous_state": previous,
                    "new_state": previous,
                    "version": version,
                }
            raw_expiry = current.get("expires_at")
            if raw_expiry is not None:
                try:
                    expired = float(raw_expiry) <= time.time()
                except (TypeError, ValueError):
                    expired = True
                if expired:
                    current["status"] = "expired"
                    current["decision_state"] = "expired"
                    current["expired_at"] = time.time()
                    current["version"] = version + 1
                    current["last_transition_id"] = transition
                    self._sessions[key] = _deep_copy(current)
                    self._hitl_pending.discard(sid)
                    self._hitl_pending_by_expiry.pop(sid, None)
                    return {
                        "changed": False,
                        "session_id": sid,
                        "reason": "expired",
                        "previous_state": previous,
                        "new_state": "expired",
                        "version": version + 1,
                    }
            if transition and last_transition_id and transition == last_transition_id:
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "transition_duplicate",
                    "previous_state": previous,
                    "new_state": previous,
                    "version": version,
                }
            if incoming_fencing > 0 and current_fencing > 0 and incoming_fencing < current_fencing:
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "stale_fencing",
                    "previous_state": previous,
                    "new_state": previous,
                    "version": version,
                }
            current_decision_state = str(current.get("decision_state") or "waiting").strip().lower()
            if current_decision_state != "waiting":
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "non_waiting",
                    "previous_state": previous,
                    "new_state": previous,
                    "version": version,
                }
            expected_request_id = ""
            request_payload = current.get("request")
            if isinstance(request_payload, dict):
                expected_request_id = str(request_payload.get("request_id") or "").strip()
            if expected_request_id and incoming_request_id != expected_request_id:
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "request_id_mismatch",
                    "previous_state": previous,
                    "new_state": previous,
                    "expected_request_id": expected_request_id,
                    "incoming_request_id": incoming_request_id,
                    "version": version,
                }
            if decision_state is None:
                return {
                    "changed": False,
                    "session_id": sid,
                    "reason": "unsupported_action",
                    "previous_state": previous,
                    "new_state": previous,
                    "version": version,
                }
            current["status"] = "responded"
            current["decision_state"] = decision_state
            current["response"] = _deep_copy(response)
            current["responded_at"] = str(responded_at)
            current["version"] = version + 1
            current["last_transition_id"] = transition
            if incoming_fencing > 0:
                current["fencing_token"] = incoming_fencing
            self._sessions[key] = _deep_copy(current)
            self._hitl_pending.discard(sid)
            self._hitl_pending_by_expiry.pop(sid, None)
            return {
                "changed": True,
                "session_id": sid,
                "reason": "responded",
                "previous_state": previous,
                "new_state": "responded",
                "decision_state": decision_state,
                "expected_request_id": expected_request_id,
                "version": version + 1,
                "transition_id": transition,
                "fencing_token": _coerce_int(current.get("fencing_token"), 0),
            }


StateStoreBackend = StateStore | InMemoryStateStore

_state_store: StateStoreBackend | None = None
_state_store_lock = asyncio.Lock()


async def get_state_store() -> StateStoreBackend:
    """Return a singleton state store, falling back to in-memory if Redis is down."""
    global _state_store  # noqa: PLW0603
    async with _state_store_lock:
        if _state_store is None:
            redis_store = StateStore()
            try:
                await redis_store.connect()
                _state_store = redis_store
            except Exception as exc:  # noqa: BLE001
                logger.warning("Redis unavailable on first connect", error=str(exc))
                restarted = await ensure_infra_services(["redis"])
                if restarted:
                    try:
                        await redis_store.connect()
                        _state_store = redis_store
                        logger.info("Redis recovered after infrastructure auto-start")
                    except Exception as retry_exc:  # noqa: BLE001
                        logger.warning(
                            "Redis still unavailable after auto-start; using in-memory fallback",
                            error=str(retry_exc),
                        )
                if _state_store is None:
                    fallback = InMemoryStateStore()
                    await fallback.connect()
                    _state_store = fallback
        elif isinstance(_state_store, StateStore):
            # Redis can become unavailable after startup (service crash/restart).
            # In that case, switch to in-memory fallback to keep task execution alive.
            try:
                if _state_store._client is None:  # noqa: SLF001
                    await _state_store.connect()
                if _state_store._client is None:  # noqa: SLF001
                    raise RuntimeError("Redis client unavailable")
                await _state_store._client.ping()  # noqa: SLF001
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Redis became unavailable; attempting infrastructure auto-start",
                    error=str(exc),
                )
                restarted = await ensure_infra_services(["redis"])
                if restarted:
                    try:
                        await _state_store.connect()
                        if _state_store._client is None:  # noqa: SLF001
                            raise RuntimeError("Redis client unavailable after auto-start")
                        await _state_store._client.ping()  # noqa: SLF001
                        logger.info("Redis connectivity restored after infrastructure auto-start")
                        return _state_store
                    except Exception as retry_exc:  # noqa: BLE001
                        logger.warning(
                            "Redis reconnect failed after auto-start; using in-memory fallback",
                            error=str(retry_exc),
                        )
                try:
                    await _state_store.disconnect()
                except Exception as disconnect_exc:  # noqa: BLE001
                    logger.warning(
                        "Failed to disconnect Redis state store before fallback",
                        error=str(disconnect_exc),
                    )
                fallback = InMemoryStateStore()
                await fallback.connect()
                _state_store = fallback
        return _state_store
