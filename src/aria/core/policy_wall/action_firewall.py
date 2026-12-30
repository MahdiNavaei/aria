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


    async def check_reviewed_fill(self, proof: Any) -> bool:
        """Evaluate the exact target privately, never return raw evidence."""
        from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness  # noqa: PLC0415

        if type(proof) is not ReviewedFillReadiness:
            return False
        try:
            boundary = await proof.boundary_context()
            params = await proof.inspect_risk_parameters()
            captured = await proof.inspect_restrictive_metadata()
            if boundary is None or params is None or captured is None:
                return False
            if captured.get("irreversible_action") or captured.get("ambiguous_action"):
                return False
            result = self.evaluate(capability="web.fill", parameters=params, metadata=captured,
                                   runtime_url=boundary["observed_url"], requires_confirmation=True)
            return result.policy.decision.value == "allow" and await proof.validate_current()
        except Exception:  # noqa: BLE001
            return False


_ACTION_FIREWALL: ActionFirewall | None = None


def get_action_firewall() -> ActionFirewall:
    """Return singleton action firewall."""

    global _ACTION_FIREWALL  # noqa: PLW0603
    if _ACTION_FIREWALL is None:
        _ACTION_FIREWALL = ActionFirewall()
    return _ACTION_FIREWALL

