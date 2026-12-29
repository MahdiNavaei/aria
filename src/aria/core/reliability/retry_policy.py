"""Retry policy primitives for run/step/action reliability semantics."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import yaml


class ErrorClass(str, Enum):
    """High-level error classes used for retry decisions."""

    TRANSIENT = "transient"
    PERMANENT = "permanent"


@dataclass(frozen=True)
class RetryProfile:
    """Retry profile for one operation class."""

    max_attempts: int
    max_total_seconds: float
    base_delay_seconds: float
    max_delay_seconds: float
    jitter_ratio: float
    retry_budget_per_run: int


@dataclass(frozen=True)
class RetryDecision:
    """Decision produced by retry engine."""

    should_retry: bool
    error_class: ErrorClass
    reason: str
    delay_seconds: float = 0.0


_TRANSIENT_DEFAULT = {
    "timeouterror",
    "connectionerror",
    "oserror",
    "kafkaerror",
    "rediserror",
}
_TRANSIENT_KEYWORDS = (
    "timeout",
    "temporarily unavailable",
    "connection reset",
    "network",
    "rate limit",
    "too many requests",
    "service unavailable",
    "503",
)
_PERMANENT_KEYWORDS = (
    "validation",
    "schema",
    "forbidden",
    "unauthorized",
    "permission denied",
    "invalid",
    "malformed",
)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _normalize_profile(raw: dict[str, Any]) -> RetryProfile:
    max_attempts = max(1, int(raw.get("max_attempts", 3)))
    max_total_seconds = max(0.1, float(raw.get("max_total_seconds", 30.0)))
    base_delay_seconds = max(0.0, float(raw.get("base_delay_seconds", 0.2)))
    max_delay_seconds = max(base_delay_seconds, float(raw.get("max_delay_seconds", 5.0)))
    jitter_ratio = max(0.0, float(raw.get("jitter_ratio", 0.2)))
    retry_budget_per_run = max(1, int(raw.get("retry_budget_per_run", 20)))
    return RetryProfile(
        max_attempts=max_attempts,
        max_total_seconds=max_total_seconds,
        base_delay_seconds=base_delay_seconds,
        max_delay_seconds=max_delay_seconds,
        jitter_ratio=jitter_ratio,
        retry_budget_per_run=retry_budget_per_run,
    )


class RetryPolicyEngine:
    """Classify failures and compute bounded retry decisions."""

    def __init__(
        self,
        *,
        defaults: RetryProfile,
        profiles: dict[str, RetryProfile],
        transient_types: set[str],
        transient_keywords: tuple[str, ...],
        permanent_keywords: tuple[str, ...],
    ) -> None:
        self._defaults = defaults
        self._profiles = profiles
        self._transient_types = transient_types
        self._transient_keywords = transient_keywords
        self._permanent_keywords = permanent_keywords

    @classmethod
    def from_file(cls, path: Path | None = None) -> RetryPolicyEngine:
        """Load retry policy from YAML file."""
        policy_path = path or (_project_root() / "config" / "retry_policy.yml")
        data: dict[str, Any] = {}
        if policy_path.exists():
            loaded = yaml.safe_load(policy_path.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict):
                data = loaded

        defaults = _normalize_profile(data.get("defaults", {}))
        raw_profiles = data.get("profiles", {})
        profiles: dict[str, RetryProfile] = {}
        if isinstance(raw_profiles, dict):
            for op, profile in raw_profiles.items():
                if isinstance(profile, dict):
                    profiles[str(op)] = _normalize_profile(profile)

        transient_types = {
            item.lower()
            for item in data.get("transient_error_types", [])
            if isinstance(item, str) and item.strip()
        } or set(_TRANSIENT_DEFAULT)
        transient_keywords = tuple(
            str(item).lower()
            for item in data.get("transient_error_keywords", [])
            if isinstance(item, str) and item.strip()
        ) or _TRANSIENT_KEYWORDS
        permanent_keywords = tuple(
            str(item).lower()
            for item in data.get("permanent_error_keywords", [])
            if isinstance(item, str) and item.strip()
        ) or _PERMANENT_KEYWORDS

        return cls(
            defaults=defaults,
            profiles=profiles,
            transient_types=transient_types,
            transient_keywords=transient_keywords,
            permanent_keywords=permanent_keywords,
        )

    def profile_for(self, operation: str) -> RetryProfile:
        """Return configured profile for operation name."""
        return self._profiles.get(str(operation), self._defaults)

    def classify_error(self, exc: BaseException) -> ErrorClass:
        """Classify exception as transient or permanent."""
        exc_type = exc.__class__.__name__.lower()
        message = str(exc).lower()

        if any(marker in message for marker in self._permanent_keywords):
            return ErrorClass.PERMANENT
        if exc_type in self._transient_types:
            return ErrorClass.TRANSIENT
        if any(marker in message for marker in self._transient_keywords):
            return ErrorClass.TRANSIENT
        return ErrorClass.PERMANENT

    def compute_delay(self, *, profile: RetryProfile, attempt: int) -> float:
        """Return capped exponential backoff with jitter."""
        exponent = max(0, int(attempt) - 1)
        delay = min(profile.max_delay_seconds, profile.base_delay_seconds * (2**exponent))
        if delay <= 0:
            return 0.0
        if profile.jitter_ratio <= 0:
            return delay
        jitter_scale = random.uniform(max(0.0, 1.0 - profile.jitter_ratio), 1.0 + profile.jitter_ratio)
        return max(0.0, delay * jitter_scale)

    def decide(
        self,
        *,
        operation: str,
        exc: BaseException,
        attempt: int,
        started_monotonic: float,
        run_retry_count: int,
    ) -> RetryDecision:
        """Return retry decision for one failed attempt."""
        profile = self.profile_for(operation)
        error_class = self.classify_error(exc)
        if error_class is ErrorClass.PERMANENT:
            return RetryDecision(False, error_class, "permanent_error")
        if attempt >= profile.max_attempts:
            return RetryDecision(False, error_class, "max_attempts_exceeded")
        elapsed = max(0.0, time.monotonic() - started_monotonic)
        if elapsed >= profile.max_total_seconds:
            return RetryDecision(False, error_class, "max_total_seconds_exceeded")
        if run_retry_count >= profile.retry_budget_per_run:
            return RetryDecision(False, error_class, "run_retry_budget_exceeded")
        delay = self.compute_delay(profile=profile, attempt=attempt)
        return RetryDecision(True, error_class, "transient_retry", delay_seconds=delay)

