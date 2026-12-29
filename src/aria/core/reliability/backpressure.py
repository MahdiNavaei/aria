"""Backpressure and rate limiting primitives for event workers."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class BucketConfig:
    """Token bucket configuration."""

    rate_per_second: float
    burst: float


@dataclass(frozen=True)
class RateLimitDecision:
    """Result of token consumption attempt."""

    allowed: bool
    retry_after_seconds: float


class TokenBucketLimiter:
    """Async-safe keyed token bucket limiter."""

    def __init__(self, default_config: BucketConfig, overrides: dict[str, BucketConfig] | None = None) -> None:
        self._default = default_config
        self._overrides = overrides or {}
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = asyncio.Lock()

    def _cfg(self, key: str) -> BucketConfig:
        return self._overrides.get(key, self._default)

    async def consume(self, key: str, *, cost: float = 1.0) -> RateLimitDecision:
        """Attempt to consume tokens for key."""
        now = time.monotonic()
        normalized_key = str(key or "default")
        cfg = self._cfg(normalized_key)
        safe_rate = max(0.001, float(cfg.rate_per_second))
        capacity = max(1.0, float(cfg.burst))
        requested = max(0.0, float(cost))
        async with self._lock:
            tokens, last = self._buckets.get(normalized_key, (capacity, now))
            elapsed = max(0.0, now - last)
            tokens = min(capacity, tokens + (elapsed * safe_rate))
            if tokens >= requested:
                tokens -= requested
                self._buckets[normalized_key] = (tokens, now)
                return RateLimitDecision(allowed=True, retry_after_seconds=0.0)
            deficit = max(0.0, requested - tokens)
            retry_after = deficit / safe_rate
            self._buckets[normalized_key] = (tokens, now)
            return RateLimitDecision(allowed=False, retry_after_seconds=retry_after)


@dataclass(frozen=True)
class InflightConfig:
    """In-flight backpressure thresholds."""

    max_inflight: int
    pause_threshold: int
    resume_threshold: int


class InflightBackpressure:
    """Determine when workers should pause/resume consumption."""

    def __init__(self, config: InflightConfig) -> None:
        safe_max = max(1, int(config.max_inflight))
        pause = max(1, int(config.pause_threshold))
        resume = max(0, int(config.resume_threshold))
        if pause < resume:
            pause = resume
        if pause > safe_max:
            pause = safe_max
        if resume >= pause:
            resume = max(0, pause - 1)
        self.config = InflightConfig(
            max_inflight=safe_max,
            pause_threshold=pause,
            resume_threshold=resume,
        )

    def should_pause(self, in_flight: int) -> bool:
        """Return True when consumption should pause."""
        return int(in_flight) >= self.config.pause_threshold

    def should_resume(self, in_flight: int) -> bool:
        """Return True when consumption can resume."""
        return int(in_flight) <= self.config.resume_threshold


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def load_rate_limits(path: Path | None = None) -> tuple[TokenBucketLimiter, InflightBackpressure]:
    """Load rate limits and in-flight backpressure config from YAML."""
    file_path = path or (_project_root() / "config" / "rate_limits.yml")
    raw: dict[str, Any] = {}
    if file_path.exists():
        loaded = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            raw = loaded

    default_rate = float(raw.get("default", {}).get("rate_per_second", 20.0))
    default_burst = float(raw.get("default", {}).get("burst", 40.0))
    default_cfg = BucketConfig(rate_per_second=max(0.001, default_rate), burst=max(1.0, default_burst))

    overrides: dict[str, BucketConfig] = {}
    for key, value in (raw.get("overrides", {}) or {}).items():
        if not isinstance(value, dict):
            continue
        rate = float(value.get("rate_per_second", default_cfg.rate_per_second))
        burst = float(value.get("burst", default_cfg.burst))
        overrides[str(key)] = BucketConfig(rate_per_second=max(0.001, rate), burst=max(1.0, burst))

    inflight_raw = raw.get("inflight", {}) or {}
    inflight_cfg = InflightConfig(
        max_inflight=max(1, int(inflight_raw.get("max_inflight", 8))),
        pause_threshold=max(1, int(inflight_raw.get("pause_threshold", 8))),
        resume_threshold=max(0, int(inflight_raw.get("resume_threshold", 4))),
    )

    limiter = TokenBucketLimiter(default_cfg, overrides=overrides)
    controller = InflightBackpressure(inflight_cfg)
    return limiter, controller

