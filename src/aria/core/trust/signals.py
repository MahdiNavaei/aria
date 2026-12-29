"""Trust signal collectors.

Collect runtime signals from SemanticMemory, ArtifactStore, and execution
history to compute trust confidence scores.
Based on HTC (Holistic Trajectory Calibration) research from Salesforce AI, 2025.
"""

from __future__ import annotations

import re as _re
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SignalType(str, Enum):
    ENVIRONMENT = "environment"
    SKILL = "skill"
    EXECUTION = "execution"
    USER_FEEDBACK = "user_feedback"


class TrustSignal(BaseModel):
    signal_type: SignalType
    name: str
    value: float
    weight: float = 1.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    source: str = ""
    details: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Individual collectors (lightweight; never crash)
# ---------------------------------------------------------------------------


async def collect_environment_signals(
    domain: str,
    page_url: str | None = None,
) -> dict[str, float]:
    """Collect environment signals by querying SemanticMemory for domain familiarity."""
    signals: dict[str, float] = {}
    try:
        # Query SemanticMemory for skills in this domain
        from aria.core.memory import SemanticMemory  # noqa: PLC0415

        sem = SemanticMemory()
        skills = await sem.find_skills(domain, domain, limit=10)
        domain_familiarity = min(1.0, len(skills) * 0.15) if skills else 0.2
        signals["domain_familiarity"] = domain_familiarity

        if page_url:
            # Check if we have UIRefs for patterns matching this URL
            policies = await sem.find_policies(f"url:{page_url}", limit=5)
            signals["page_pattern_match"] = min(1.0, len(policies) * 0.2) if policies else 0.3

        env_scores = list(signals.values())
        signals["environment"] = sum(env_scores) / len(env_scores) if env_scores else 0.3
    except Exception as exc:  # noqa: BLE001
        logger.debug("Environment signal collection failed, using defaults", error=str(exc))
        signals["environment"] = 0.5
    return signals


async def collect_skill_signals(
    domain: str,
    capability: str | None = None,
) -> dict[str, float]:
    """Collect skill signals by querying ArtifactStore for skill status and success rates."""
    signals: dict[str, float] = {}
    try:
        from aria.core.artifacts.store import get_artifact_store  # noqa: PLC0415

        store = get_artifact_store()
        # Check if we have artifacts for this domain/capability
        index = store._load_index()
        relevant = [
            m for m in index.values()
            if m.artifact_type.value == "skill"
            and (capability is None or capability in str(m.tags))
        ]

        if relevant:
            # Compute average success rate across relevant skills
            total_success = sum(m.success_count for m in relevant)
            total_use = sum(m.use_count for m in relevant)
            success_rate = total_success / max(1, total_use)

            # Status-based scoring
            stable_count = sum(1 for m in relevant if m.status.value == "stable")
            status_score = stable_count / len(relevant)

            signals["skill_success_rate"] = success_rate
            signals["skill_status"] = status_score
            signals["skill"] = success_rate * 0.6 + status_score * 0.4
        else:
            # No skills found for this capability
            signals["skill"] = 0.3
    except Exception as exc:  # noqa: BLE001
        logger.debug("Skill signal collection failed, using defaults", error=str(exc))
        signals["skill"] = 0.5
    return signals


async def collect_execution_signals(
    session_id: str | None = None,
    window_minutes: int = 30,
) -> dict[str, float]:
    """Collect execution signals from recent execution history."""
    signals: dict[str, float] = {}
    try:
        # Try to get execution history from state store
        if session_id:
            from aria.adapters.redis.state_store import get_state_store  # noqa: PLC0415

            store = await get_state_store()
            recent = await store.get_memory(session_id, limit=20)

            if recent:
                successes = sum(1 for r in recent if isinstance(r, dict) and r.get("success"))
                total = len(recent)
                success_rate = successes / max(1, total)

                # Time since last failure
                failures = [
                    r for r in recent
                    if isinstance(r, dict) and not r.get("success") and r.get("timestamp")
                ]
                if failures:
                    time_since_failure = 0.5  # Recent failure
                else:
                    time_since_failure = 0.9  # No recent failures

                signals["recent_success_rate"] = success_rate
                signals["time_since_failure"] = time_since_failure
                signals["execution"] = success_rate * 0.6 + time_since_failure * 0.4
            else:
                signals["execution"] = 0.6  # No history = moderate confidence
        else:
            signals["execution"] = 0.6
    except Exception as exc:  # noqa: BLE001
        logger.debug("Execution signal collection failed, using defaults", error=str(exc))
        signals["execution"] = 0.5
    return signals


def pattern_matches(url: str, pattern: str) -> bool:
    """Check if *url* matches a glob-like *pattern*."""
    regex = pattern.replace("*", ".*").replace("?", ".?")
    return bool(_re.match(regex, url, _re.IGNORECASE))


async def collect_signals(
    domain: str,
    page_url: str | None = None,
    capability: str | None = None,
    session_id: str | None = None,
) -> dict[str, float]:
    """Aggregate all trust signals."""
    all_signals: dict[str, float] = {}
    all_signals.update(await collect_environment_signals(domain, page_url))
    all_signals.update(await collect_skill_signals(domain, capability))
    all_signals.update(await collect_execution_signals(session_id))
    return all_signals
