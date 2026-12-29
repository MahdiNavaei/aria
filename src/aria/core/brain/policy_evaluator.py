"""Active policy evaluation for ARIA Brain."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PolicyActionType(str, Enum):
    """Policy action types."""

    REQUIRE_HUMAN = "require_human"
    REQUIRE_VISION = "require_vision"
    BLOCK = "block"
    ALLOW = "allow"
    SKIP = "skip"
    RETRY_WITH_CONFIG = "retry_with_config"
    ESCALATE = "escalate"
    LOG_WARNING = "log_warning"
    PREFER_SKILL = "prefer_skill"
    INCREASE_TIMEOUT = "increase_timeout"
    SET_FLAG = "set_flag"


@dataclass(frozen=True)
class PolicyDecision:
    """Decision result for a matching policy."""

    policy_id: str
    policy_name: str
    priority: int
    actions: list[dict[str, Any]]
    reason: str
    confidence: float


class PolicyEvaluator:
    """Evaluate policies before action execution."""

    def __init__(self) -> None:
        self.semantic_memory = SemanticMemory()
        self._policy_cache: dict[str, list[dict[str, Any]]] = {}
        self._cache_ttl = 300
        self._cache_time: datetime | None = None

    async def evaluate(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> PolicyDecision | None:
        policies = await self._get_policies(
            domain=context.get("domain"),
            capability=capability,
        )
        if not policies:
            return None

        policies = sorted(
            policies,
            key=lambda p: p.get("priority", 0),
            reverse=True,
        )

        for policy in policies:
            decision = self._evaluate_policy(policy, capability, parameters, context)
            if decision:
                logger.info(
                    "Policy matched",
                    policy_id=decision.policy_id,
                    action_count=len(decision.actions),
                    capability=capability,
                )
                return decision
        return None

    async def _get_policies(
        self,
        domain: str | None,
        capability: str,
    ) -> list[dict[str, Any]]:
        cache_key = f"{domain or 'global'}:{capability}"
        if self._cache_time and (datetime.now(UTC) - self._cache_time).seconds < self._cache_ttl:
            if cache_key in self._policy_cache:
                return self._policy_cache[cache_key]

        query = f"{domain or 'global'}:{capability}"
        try:
            policies = await self.semantic_memory.find_policies(query, limit=10)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Policy lookup failed", error=str(exc))
            policies = []
        definitions: list[dict[str, Any]] = []
        for entry in policies:
            definition = entry.get("definition") or entry
            if self._is_policy_applicable(definition, domain, capability):
                definitions.append(definition)

        self._policy_cache[cache_key] = definitions
        self._cache_time = datetime.now(UTC)
        return definitions

    def _is_policy_applicable(
        self,
        policy: dict[str, Any],
        domain: str | None,
        capability: str,
    ) -> bool:
        scope = policy.get("scope") or {}
        if scope.get("global"):
            return True
        domains = scope.get("domains") or []
        if domains and domain and domain not in domains:
            return False
        capabilities = scope.get("capabilities") or []
        if capabilities and capability not in capabilities:
            return False
        return True

    def _evaluate_policy(
        self,
        policy: dict[str, Any],
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> PolicyDecision | None:
        conditions = policy.get("conditions", [])
        for condition in conditions:
            if not self._check_condition(condition, capability, parameters, context):
                return None

        actions = policy.get("actions")
        if not actions and policy.get("action"):
            actions = [{"type": "allow", "parameters": {}, "message": policy.get("action")}]
        if not actions:
            return None

        return PolicyDecision(
            policy_id=policy.get("policy_id", "unknown"),
            policy_name=policy.get("name", "Unnamed Policy"),
            priority=policy.get("priority", 0),
            actions=actions,
            reason=policy.get("description", "Policy matched"),
            confidence=policy.get("metadata", {}).get("confidence", 1.0),
        )

    def _check_condition(
        self,
        condition: dict[str, Any],
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> bool:
        condition_type = condition.get("type")
        value = condition.get("value")
        negate = bool(condition.get("negate", False))

        def _apply(result: bool) -> bool:
            return not result if negate else result

        if condition_type == "capability_match":
            pattern = value or ""
            return _apply(fnmatch.fnmatch(capability, pattern) or capability in (value or []))
        if condition_type == "domain_match":
            domains = value or []
            return _apply(context.get("domain") in domains)
        if condition_type == "blocker_detected":
            blockers = context.get("blockers") or []
            return _apply(value in blockers)
        if condition_type == "error_code_match":
            return _apply(context.get("error_code") == value)
        if condition_type == "match_score_below":
            score = context.get("match_score")
            return _apply(score is not None and score < float(value))
        if condition_type == "match_score_above":
            score = context.get("match_score")
            return _apply(score is not None and score > float(value))
        if condition_type == "risk_level_match":
            return _apply(context.get("risk_level") in (value or []))
        if condition_type == "retry_count_exceeded":
            threshold = int(value or 0)
            return _apply(context.get("retry_count", 0) >= threshold)
        if condition_type == "state_check":
            # Simple key-based check: expects value like {"key": "flags.decision", "equals": "apply"}
            if isinstance(value, dict):
                key = value.get("key")
                expected = value.get("equals")
                if key:
                    actual = _extract_context_value(context, key)
                    return _apply(actual == expected)
            return False
        if condition_type == "custom":
            return _apply(False)

        return False

    def clear_cache(self) -> None:
        self._policy_cache.clear()
        self._cache_time = None


def _extract_context_value(context: dict[str, Any], path: str) -> Any:
    parts = path.split(".")
    current: Any = context
    for part in parts:
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


_policy_evaluator: PolicyEvaluator | None = None


def get_policy_evaluator() -> PolicyEvaluator:
    """Get policy evaluator singleton."""
    global _policy_evaluator  # noqa: PLW0603
    if _policy_evaluator is None:
        _policy_evaluator = PolicyEvaluator()
    return _policy_evaluator
