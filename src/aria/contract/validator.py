"""UI Contract Validator v1.0 — validates all UI actions."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

from pydantic import BaseModel

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class UIActionType(str, Enum):
    """Allowed UI action types."""

    START_TASK = "start_task"
    PAUSE_TASK = "pause_task"
    RESUME_TASK = "resume_task"
    STOP_TASK = "stop_task"
    HITL_RESPOND = "hitl_respond"
    SEND_CHAT = "send_chat"
    TOGGLE_FEATURE = "toggle_feature"
    VIEW_SCREENSHOT = "view_screenshot"
    VIEW_ACTIVITY_LOG = "view_activity_log"
    VIEW_PLAN_STEPS = "view_plan_steps"
    VIEW_STATUS = "view_status"


class ValidationResult(BaseModel):
    """Result of UI action validation."""

    allowed: bool
    reason: str | None = None
    requires_confirmation: bool = False
    rate_limit_info: dict[str, Any] | None = None


_FORBIDDEN_ACTIONS = frozenset([
    "execute_tools",
    "mutate_memory",
    "inject_events",
    "override_safety",
    "force_trust_level",
    "silence_hitl_timeout",
])


class UIContractValidator:
    """Validate UI actions against UI Contract v1.0."""

    def __init__(self) -> None:
        self._rate_limits: dict[str, list[datetime]] = defaultdict(list)
        self._rate_config: dict[UIActionType, dict[str, int]] = {
            UIActionType.SEND_CHAT: {"max": 10, "window_seconds": 60},
        }

    def validate_action(
        self,
        action_type: str,
        payload: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> ValidationResult:
        ctx = context or {}

        # Unknown or forbidden
        try:
            action = UIActionType(action_type)
        except ValueError:
            if action_type in _FORBIDDEN_ACTIONS:
                return ValidationResult(allowed=False, reason=f"'{action_type}' is forbidden by UI Contract")
            return ValidationResult(allowed=False, reason=f"Unknown action: {action_type}")

        # Preconditions
        pre = self._check_preconditions(action, ctx)
        if not pre.allowed:
            return pre

        # Rate limit
        rl = self._check_rate_limit(action)
        if not rl.allowed:
            return rl

        confirmation = action == UIActionType.STOP_TASK
        return ValidationResult(allowed=True, requires_confirmation=confirmation)

    # ------------------------------------------------------------------

    @staticmethod
    def _check_preconditions(action: UIActionType, ctx: dict[str, Any]) -> ValidationResult:
        status = ctx.get("task_status", "idle")
        if action == UIActionType.PAUSE_TASK and status != "running":
            return ValidationResult(allowed=False, reason="Task must be running to pause")
        if action == UIActionType.RESUME_TASK and status != "paused":
            return ValidationResult(allowed=False, reason="Task must be paused to resume")
        if action == UIActionType.STOP_TASK and status not in {"running", "paused"}:
            return ValidationResult(allowed=False, reason="Task must be running or paused to stop")
        if action == UIActionType.HITL_RESPOND and not ctx.get("hitl_active"):
            return ValidationResult(allowed=False, reason="No active HITL request")
        return ValidationResult(allowed=True)

    def _check_rate_limit(self, action: UIActionType) -> ValidationResult:
        cfg = self._rate_config.get(action)
        if not cfg:
            return ValidationResult(allowed=True)
        now = datetime.now()
        window = now - timedelta(seconds=cfg["window_seconds"])
        key = action.value
        self._rate_limits[key] = [t for t in self._rate_limits[key] if t > window]
        if len(self._rate_limits[key]) >= cfg["max"]:
            return ValidationResult(allowed=False, reason=f"Rate limit: {cfg['max']}/{cfg['window_seconds']}s", rate_limit_info=cfg)
        self._rate_limits[key].append(now)
        return ValidationResult(allowed=True)

    @staticmethod
    def get_allowed_actions() -> list[str]:
        return [a.value for a in UIActionType]

    @staticmethod
    def get_forbidden_actions() -> list[str]:
        return sorted(_FORBIDDEN_ACTIONS)


_validator: UIContractValidator | None = None


def get_contract_validator() -> UIContractValidator:
    global _validator  # noqa: PLW0603
    if _validator is None:
        _validator = UIContractValidator()
    return _validator
