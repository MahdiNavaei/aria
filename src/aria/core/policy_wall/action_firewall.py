"""Action firewall before adapter execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aria.core.policy_wall.engine import get_policy_wall_engine
from aria.core.policy_wall.models import ActionPolicyRequest, PolicyEvaluation


@dataclass(slots=True, frozen=True)
class ActionFirewallResult:
    """Action firewall evaluation output."""

    policy: PolicyEvaluation
    runtime_destination: str | None


class ActionFirewall:
    """Evaluate action requests prior to hand/adapter execution."""

    def evaluate(
        self,
        *,
        capability: str,
        parameters: dict[str, Any],
        metadata: dict[str, Any],
        runtime_url: str | None = None,
        requires_confirmation: bool = False,
    ) -> ActionFirewallResult:
        request = ActionPolicyRequest(
            capability=capability,
            parameters=dict(parameters or {}),
            metadata=dict(metadata or {}),
            runtime_url=runtime_url,
            requires_confirmation=requires_confirmation,
        )
        policy = get_policy_wall_engine().evaluate_action(request)
        return ActionFirewallResult(policy=policy, runtime_destination=request.runtime_url)


_ACTION_FIREWALL: ActionFirewall | None = None


def get_action_firewall() -> ActionFirewall:
    """Return singleton action firewall."""

    global _ACTION_FIREWALL  # noqa: PLW0603
    if _ACTION_FIREWALL is None:
        _ACTION_FIREWALL = ActionFirewall()
    return _ACTION_FIREWALL

