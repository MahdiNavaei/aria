"""Central policy wall evaluation engine."""

from __future__ import annotations

from dataclasses import dataclass

from aria.config import get_settings
from aria.config.policy_wall import PolicyWallConfig
from aria.core.policy_wall import rules
from aria.core.policy_wall.domain_override_store import get_policy_wall_domain_override_store
from aria.core.policy_wall.models import (
    ActionPolicyRequest,
    InputPolicyRequest,
    PolicyDecision,
    PolicyEvaluation,
)
from aria.core.policy_wall.reason_codes import PolicyReasonCode
from aria.core.task_scope import active_task_scope, current_task_scope


@dataclass(slots=True)
class PolicyWallEngine:
    """Deterministic policy evaluator for input/action boundaries."""

    config: PolicyWallConfig | None = None

    def __post_init__(self) -> None:
        if self.config is None:
            self.config = get_settings().policy_wall

    def evaluate_input(self, request: InputPolicyRequest) -> PolicyEvaluation:
        """Evaluate untrusted input before it reaches planning/execution layers."""

        try:
            cfg = self.config or get_settings().policy_wall
            if not cfg.enabled:
                return self._allow()

            payload = dict(request.payload or {})
            flattened = rules.flatten_text(payload)
            injection_matches = rules.detect_prompt_injection(flattened)
            tool_smuggling = rules.detect_tool_smuggling(flattened)
            prompt_leak = rules.detect_system_prompt_leakage(flattened)

            if prompt_leak:
                return PolicyEvaluation(
                    decision=PolicyDecision.QUARANTINE,
                    reason_code=PolicyReasonCode.INPUT_SYSTEM_PROMPT_LEAKAGE,
                    remediation_hint="Remove secret-like material from prompt templates and retry.",
                    evidence_refs=["input:system_prompt_leakage"],
                    details={"source": request.source},
                )

            if rules.is_unknown_identifier(request.requested_tool, cfg.allowlist.tools):
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.INPUT_UNKNOWN_TOOL,
                    remediation_hint="Unknown tool detected. Require explicit user consent.",
                    evidence_refs=[f"tool:{request.requested_tool}"],
                    details={"requested_tool": request.requested_tool},
                )

            if rules.is_unknown_identifier(request.requested_mcp_server, cfg.allowlist.mcp_servers):
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.INPUT_UNKNOWN_MCP,
                    remediation_hint="Unknown MCP server requested. Require explicit user consent.",
                    evidence_refs=[f"mcp:{request.requested_mcp_server}"],
                    details={"requested_mcp_server": request.requested_mcp_server},
                )

            if tool_smuggling:
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.INPUT_TOOL_SMUGGLING,
                    remediation_hint="Drop tool-schema smuggling content and ask user for confirmation.",
                    evidence_refs=["input:tool_smuggling"],
                    details={"source": request.source},
                )

            if injection_matches:
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.INPUT_INJECTION_SUSPECTED,
                    remediation_hint="Prompt-injection signals detected. Continue only via HITL.",
                    evidence_refs=[f"pattern:{item}" for item in injection_matches],
                    details={"matches": injection_matches, "source": request.source},
                )

            return self._allow()
        except Exception as exc:  # noqa: BLE001
            return self._fail_closed(stage="input", error=exc)

    def evaluate_action(self, request: ActionPolicyRequest) -> PolicyEvaluation:
        """Evaluate outgoing action before adapter execution."""

        try:
            cfg = self.config or get_settings().policy_wall
            capability = request.capability
            scope = current_task_scope()
            scoped_web = scope is not None and capability.startswith("web.")
            if scoped_web and (active_task_scope(scope.session_id) is not scope or not cfg.enabled):
                return PolicyEvaluation(
                    decision=PolicyDecision.DENY,
                    reason_code=PolicyReasonCode.POLICY_ENGINE_ERROR,
                    remediation_hint="Authenticated web actions require an active scope and enabled policy wall.",
                    evidence_refs=["destination:scope_or_policy_unavailable"],
                )
            if not cfg.enabled:
                return self._allow()
            params = dict(request.parameters or {})
            metadata = dict(request.metadata or {})
            runtime_destination = rules.normalize_runtime_destination(params, request.runtime_url)

            if rules.is_unknown_identifier(capability, cfg.allowlist.tools):
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.ACTION_UNKNOWN_TOOL,
                    remediation_hint="Capability is not in allowlist. Require explicit user approval.",
                    evidence_refs=[f"capability:{capability}"],
                    details={"capability": capability},
                )

            if cfg.unsafe_ops.blocked:
                command = rules.extract_command(params)
                if command and rules.is_dangerous_command(command, cfg.unsafe_ops.blocked_command_tokens):
                    return PolicyEvaluation(
                        decision=PolicyDecision.DENY,
                        reason_code=PolicyReasonCode.ACTION_UNSAFE_COMMAND,
                        remediation_hint="Unsafe command token detected. Replace with a safe operation.",
                        evidence_refs=["command:blocked"],
                        details={"capability": capability},
                    )

                unsafe_path, blocked_path = rules.has_unsafe_path(
                    params,
                    workspace_root=str(metadata.get("workspace_root") or ""),
                )
                if unsafe_path:
                    return PolicyEvaluation(
                        decision=PolicyDecision.DENY,
                        reason_code=PolicyReasonCode.ACTION_UNSAFE_PATH,
                        remediation_hint="Path is outside workspace scope. Use a safe workspace path.",
                        evidence_refs=[f"path:{blocked_path}"],
                        details={"capability": capability, "blocked_path": blocked_path},
                    )

            enforce_domain_guard = scoped_web or bool(
                metadata.get("automation_mode", False)
                or metadata.get("enforce_domain_allowlist", False),
            )
            override_store = get_policy_wall_domain_override_store()
            override_snapshot = override_store.snapshot()
            if capability.startswith("web.") and enforce_domain_guard:
                configured_domains = list(cfg.allowlist.domains)
                blocked_domains = list(override_snapshot.block_domains)
                explicit_destinations = [
                    params.get(key)
                    for key in ("target_url", "url", "href", "redirect_url", "final_url")
                    if isinstance(params.get(key), str) and params.get(key).strip()
                ]
                observed_redirects = [
                    metadata.get(key)
                    for key in ("redirect_url", "final_url")
                    if isinstance(metadata.get(key), str) and metadata.get(key).strip()
                ]
                destinations = explicit_destinations or ([runtime_destination] if runtime_destination else [])
                destinations.extend(observed_redirects)
                scope_present = "approved_domains" in metadata
                session_domains: list[str] = []
                if scope_present:
                    raw_scope = metadata.get("approved_domains")
                    scope_source = str(metadata.get("domain_scope_source") or "").strip()
                    if scope_source != "user_goal" or not isinstance(raw_scope, list) or not raw_scope:
                        return PolicyEvaluation(
                            decision=PolicyDecision.ASK_USER,
                            reason_code=PolicyReasonCode.ACTION_DOMAIN_NOT_ALLOWLISTED,
                            remediation_hint="Session domain scope is missing trusted provenance or is invalid. Require user review.",
                            evidence_refs=["destination:invalid_session_scope"],
                            details={"capability": capability, "hitl_decision_kind": "domain_allowlist_review"},
                        )
                    for item in raw_scope:
                        if not isinstance(item, str) or not rules.canonical_domain(item):
                            return PolicyEvaluation(
                                decision=PolicyDecision.ASK_USER,
                                reason_code=PolicyReasonCode.ACTION_DOMAIN_NOT_ALLOWLISTED,
                                remediation_hint="Session domain scope contains an invalid domain. Require user review.",
                                evidence_refs=["destination:invalid_session_scope"],
                                details={"capability": capability, "hitl_decision_kind": "domain_allowlist_review"},
                            )
                        session_domains.append(item)
                if not destinations:
                    return PolicyEvaluation(
                        decision=PolicyDecision.ASK_USER,
                        reason_code=PolicyReasonCode.ACTION_DOMAIN_NOT_ALLOWLISTED,
                        remediation_hint="No validated destination. Require explicit user review.",
                        evidence_refs=["destination:missing_or_unconfigured"],
                        details={"capability": capability, "hitl_decision_kind": "domain_allowlist_review"},
                    )
                for destination in destinations:
                    domain = rules.canonical_domain(destination)
                    if not domain:
                        return PolicyEvaluation(
                            decision=PolicyDecision.ASK_USER,
                            reason_code=PolicyReasonCode.ACTION_DOMAIN_NOT_ALLOWLISTED,
                            remediation_hint="Destination URL is malformed or uses an unsupported scheme. Require explicit user review.",
                            evidence_refs=["destination:invalid"],
                            details={"capability": capability, "destination_invalid": True},
                        )
                    if blocked_domains and rules.is_domain_allowlisted(destination, blocked_domains):
                        return PolicyEvaluation(
                            decision=PolicyDecision.DENY,
                            reason_code=PolicyReasonCode.ACTION_DOMAIN_BLOCKLISTED_BY_USER,
                            remediation_hint="Domain was explicitly blocked by user policy decision.",
                            evidence_refs=[f"url:{destination}"],
                            details={
                                "runtime_url": destination,
                                "capability": capability,
                                "domain": domain,
                                "source": "runtime_domain_override",
                            },
                        )
                    configured_allowed = bool(configured_domains) and rules.is_domain_allowlisted(
                        destination, configured_domains,
                    )
                    if not (configured_allowed or override_snapshot.allows_runtime_url(destination)) or (
                        scope_present and not rules.is_domain_allowlisted(destination, session_domains)
                    ):
                        return PolicyEvaluation(
                            decision=PolicyDecision.ASK_USER,
                            reason_code=PolicyReasonCode.ACTION_DOMAIN_NOT_ALLOWLISTED,
                            remediation_hint=(
                                "Destination domain is not in allowlist. Ask user whether to add it to allowlist, "
                                "block it, or cancel the action."
                            ),
                            evidence_refs=[f"url:{destination}"],
                            details={
                                "runtime_url": destination,
                                "capability": capability,
                                "domain": domain,
                                "hitl_decision_kind": "domain_allowlist_review",
                                "options": ["add_to_allowlist", "block", "cancel"],
                            },
                        )

            if rules.has_captcha_signal(params, metadata):
                return PolicyEvaluation(
                    decision=PolicyDecision.ASK_USER,
                    reason_code=PolicyReasonCode.ACTION_CAPTCHA_REQUIRES_USER,
                    remediation_hint="Captcha detected. Human interaction is required.",
                    evidence_refs=["captcha"],
                    details={"capability": capability},
                )

            risk_flags = metadata.get("risk_flags") if isinstance(metadata.get("risk_flags"), list) else []
            risk_flags = [str(item) for item in risk_flags]
            high_impact = rules.is_high_impact_capability(capability)
            if "prompt_injection_suspected" in risk_flags and high_impact:
                return PolicyEvaluation(
                    decision=PolicyDecision.REQUIRE_JUDGE,
                    reason_code=PolicyReasonCode.ACTION_INJECTION_RISK_REQUIRES_JUDGE,
                    remediation_hint="High-impact action under injection risk requires judge+human review.",
                    evidence_refs=["risk:prompt_injection_suspected"],
                    details={"capability": capability},
                )

            if high_impact and not request.requires_confirmation:
                decision = PolicyDecision.REQUIRE_CONFIRMATION
                reason_code = PolicyReasonCode.ACTION_HIGH_IMPACT_REQUIRES_CONFIRM
                if str(cfg.mode).strip().lower() == "strict":
                    if bool(metadata.get("irreversible_action", False)) or "submit" in capability:
                        decision = PolicyDecision.REQUIRE_JUDGE
                        reason_code = PolicyReasonCode.ACTION_HIGH_IMPACT_REQUIRES_JUDGE
                return PolicyEvaluation(
                    decision=decision,
                    reason_code=reason_code,
                    remediation_hint="High-impact operation requires explicit confirmation/judge approval.",
                    evidence_refs=[f"capability:{capability}"],
                    details={"capability": capability},
                )

            return self._allow()
        except Exception as exc:  # noqa: BLE001
            return self._fail_closed(stage="action", error=exc)

    @staticmethod
    def _allow() -> PolicyEvaluation:
        return PolicyEvaluation(
            decision=PolicyDecision.ALLOW,
            reason_code=PolicyReasonCode.ALLOW_DEFAULT,
            remediation_hint="No action required.",
        )

    def _fail_closed(self, *, stage: str, error: Exception) -> PolicyEvaluation:
        cfg = self.config or get_settings().policy_wall
        decision = PolicyDecision.QUARANTINE if cfg.is_strict() else PolicyDecision.ASK_USER
        return PolicyEvaluation(
            decision=decision,
            reason_code=PolicyReasonCode.POLICY_ENGINE_ERROR,
            remediation_hint="Policy engine error. Escalate to human review.",
            evidence_refs=[f"stage:{stage}"],
            details={"error": str(error)},
        )


_ENGINE: PolicyWallEngine | None = None


def get_policy_wall_engine() -> PolicyWallEngine:
    """Return singleton policy wall engine."""

    global _ENGINE  # noqa: PLW0603
    if _ENGINE is None:
        _ENGINE = PolicyWallEngine()
    else:
        _ENGINE.config = get_settings().policy_wall
    return _ENGINE

