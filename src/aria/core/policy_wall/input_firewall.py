"""Input firewall for untrusted context before Brain/tool routing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aria.core.policy_wall.engine import get_policy_wall_engine
from aria.core.policy_wall.models import InputPolicyRequest, PolicyEvaluation
from aria.core.policy_wall import rules


@dataclass(slots=True, frozen=True)
class InputFirewallResult:
    """Input firewall sanitized output."""

    sanitized_payload: dict[str, Any]
    context_digest: str
    risk_flags: list[str]
    policy: PolicyEvaluation


class InputFirewall:
    """Apply context minimization + policy checks on inbound untrusted payloads."""

    def inspect(
        self,
        *,
        payload: dict[str, Any] | None,
        source: str,
        requested_tool: str | None = None,
        requested_mcp_server: str | None = None,
    ) -> InputFirewallResult:
        sanitized = rules.normalize_prompt_payload(dict(payload or {}))
        flattened = rules.flatten_text(sanitized)
        injection_matches = rules.detect_prompt_injection(flattened)
        tool_smuggling = rules.detect_tool_smuggling(flattened)

        request = InputPolicyRequest(
            source=source,
            payload=sanitized,
            requested_tool=requested_tool,
            requested_mcp_server=requested_mcp_server,
        )
        policy = get_policy_wall_engine().evaluate_input(request)

        risk_flags: list[str] = []
        if injection_matches:
            risk_flags.append("prompt_injection_suspected")
        if tool_smuggling:
            risk_flags.append("tool_spec_smuggling_suspected")
        if policy.decision.value in {"ask_user", "require_judge", "quarantine"}:
            risk_flags.append(policy.reason_code)

        digest = rules.context_digest(sanitized)
        return InputFirewallResult(
            sanitized_payload=sanitized,
            context_digest=digest,
            risk_flags=sorted(set(risk_flags)),
            policy=policy,
        )


_FIREWALL: InputFirewall | None = None


def get_input_firewall() -> InputFirewall:
    """Return singleton input firewall."""

    global _FIREWALL  # noqa: PLW0603
    if _FIREWALL is None:
        _FIREWALL = InputFirewall()
    return _FIREWALL

