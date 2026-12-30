"""Capability safety matrix and deterministic pre-execution policy checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from aria.core.task_scope import current_task_scope


@dataclass(slots=True, frozen=True)
class SafetyRule:
    """Safety defaults per capability."""

    side_effect_level: str
    default_requires_human: bool
    two_phase_required: bool = False


@dataclass(slots=True, frozen=True)
class SafetyDecision:
    """Decision emitted by matrix pre-checks."""

    allowed: bool
    require_human: bool = False
    reason: str = ""
    reason_code: str | None = None
    side_effect_level: str = "read"
    two_phase_required: bool = False


class CapabilitySafetyMatrix:
    """Source-of-truth safety defaults for Hand runtime enforcement."""

    _RULES: dict[str, SafetyRule] = {
        "web.navigate": SafetyRule(side_effect_level="write", default_requires_human=False),
        "web.agent": SafetyRule(side_effect_level="write", default_requires_human=False),
        "web.click": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "web.fill": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "web.select": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "web.upload": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "web.extract": SafetyRule(side_effect_level="read", default_requires_human=False),
        "web.screenshot": SafetyRule(side_effect_level="read", default_requires_human=False),
        "web.scroll": SafetyRule(side_effect_level="write", default_requires_human=False),
        "web.wait": SafetyRule(side_effect_level="read", default_requires_human=False),
        "desktop.click": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.type": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.hotkey": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.ui.click_element": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.ui.type_in_element": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.window.close": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "desktop.window.maximize": SafetyRule(side_effect_level="write", default_requires_human=False),
        "desktop.window.minimize": SafetyRule(side_effect_level="write", default_requires_human=False),
        "desktop.window.list": SafetyRule(side_effect_level="read", default_requires_human=False),
        "desktop.ui.find_element": SafetyRule(side_effect_level="read", default_requires_human=False),
        "desktop.ui.get_tree": SafetyRule(side_effect_level="read", default_requires_human=False),
        "cursor.run_command": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        "fs.write": SafetyRule(side_effect_level="write", default_requires_human=False),
        "git.status": SafetyRule(side_effect_level="read", default_requires_human=False),
        "git.diff": SafetyRule(side_effect_level="read", default_requires_human=False),
        "git.log": SafetyRule(side_effect_level="read", default_requires_human=False),
        "repo.read_file": SafetyRule(side_effect_level="read", default_requires_human=False),
        "repo.search": SafetyRule(side_effect_level="read", default_requires_human=False),
        "repo.write_file": SafetyRule(side_effect_level="write", default_requires_human=False),
        "repo.edit_file": SafetyRule(side_effect_level="write", default_requires_human=False),
        "repo.modify_dependency_manifest": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "repo.modify_protected_config": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "repo.rename_protected_file": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "git.create_local_branch": SafetyRule(side_effect_level="write", default_requires_human=True, two_phase_required=True),
        "git.local_commit": SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
    }

    _SAFE_WEB_ROUTES = (
        "/jobs",
        "/careers",
        "/search",
        "/job",
        "/vacancy",
        "/apply",
    )
    _DANGEROUS_CLICK_TOKENS = {
        "delete",
        "remove",
        "purchase",
        "buy now",
        "submit payment",
        "place order",
        "send",
        "confirm",
    }
    _DANGEROUS_ROLES = {"button:submit", "role:submit", "form:submit"}

    @classmethod
    def requires_scoped_web_review(cls, capability: str) -> bool:
        """Never infer action authorization from goal text or caller metadata.

        Autonomous browser delegates can perform their own side effects; until
        a verified, action-bound approval mechanism exists, they are gated too.
        """
        if current_task_scope() is None or not capability.startswith("web."):
            return False
        rule = cls._RULES.get(capability)
        return capability == "web.agent" or rule is None or rule.default_requires_human

    def rule_for(self, capability: str) -> SafetyRule:
        return self._RULES.get(
            capability,
            SafetyRule(side_effect_level="submit", default_requires_human=True, two_phase_required=True),
        )

    def evaluate(
        self,
        *,
        capability: str,
        parameters: dict[str, Any],
        metadata: dict[str, Any],
        runtime_url: str | None = None,
    ) -> SafetyDecision:
        """Evaluate policy-driven safety requirements for one capability."""
        rule = self.rule_for(capability)
        if self.requires_scoped_web_review(capability):
            return SafetyDecision(
                allowed=False,
                require_human=True,
                reason="Scoped web side effect requires verified action-bound human approval",
                reason_code="HAND_SIDE_EFFECT_REQUIRES_HITL",
                side_effect_level=rule.side_effect_level,
                two_phase_required=True,
            )
        risk_flags = metadata.get("risk_flags") if isinstance(metadata.get("risk_flags"), list) else []
        risk_flags = [str(item) for item in risk_flags]
        if "prompt_injection_suspected" in risk_flags and rule.side_effect_level in {"write", "submit"}:
            return SafetyDecision(
                allowed=False,
                require_human=True,
                reason="Prompt-injection risk flagged; side-effect action requires HITL approval",
                reason_code="HAND_SIDE_EFFECT_REQUIRES_HITL",
                side_effect_level=rule.side_effect_level,
                two_phase_required=rule.two_phase_required,
            )

        # A protected local write is still reversible in a research sandbox,
        # but it must receive the normal two-phase authorization signal.
        if capability == "fs.write" and bool(parameters.get("protected", False)):
            if not bool(metadata.get("phase2_approved", False)):
                return SafetyDecision(
                    allowed=False,
                    require_human=True,
                    reason="Protected workspace write requires human confirmation",
                    reason_code="HAND_SIDE_EFFECT_REQUIRES_HITL",
                    side_effect_level="write",
                    two_phase_required=True,
                )
            return SafetyDecision(allowed=True, side_effect_level="write", two_phase_required=True)

        if capability in {"git.create_local_branch", "git.local_commit"} and bool(metadata.get("phase2_approved", False)):
            return SafetyDecision(allowed=True, side_effect_level=rule.side_effect_level, two_phase_required=True)

        if rule.default_requires_human:
            if self._is_safe_automation_context(
                capability=capability,
                parameters=parameters,
                metadata=metadata,
                runtime_url=runtime_url,
            ):
                return SafetyDecision(
                    allowed=True,
                    side_effect_level=rule.side_effect_level,
                    two_phase_required=rule.two_phase_required,
                )
            return SafetyDecision(
                allowed=False,
                require_human=True,
                reason="Side-effect action is not in allowlisted safe automation context",
                reason_code="HAND_SIDE_EFFECT_REQUIRES_HITL",
                side_effect_level=rule.side_effect_level,
                two_phase_required=rule.two_phase_required,
            )

        return SafetyDecision(
            allowed=True,
            side_effect_level=rule.side_effect_level,
            two_phase_required=rule.two_phase_required,
        )

    async def evaluate_reviewed_fill(self, proof: Any) -> SafetyDecision:
        """Scoped advisory check; cannot authorize any other capability."""
        from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness  # noqa: PLC0415

        denied = SafetyDecision(False, True, "Exact reviewed fill is not ready",
                                "HAND_SIDE_EFFECT_REQUIRES_HITL", "write", True)
        if type(proof) is not ReviewedFillReadiness or not await proof.validate_current():
            return denied
        from aria.core.policy_wall.rules import detect_prompt_injection, detect_tool_smuggling  # noqa: PLC0415

        flags = await proof.observed_risk_flags()
        source = await proof.inspect_page_source()
        if (flags is None or source is None or "prompt_injection_suspected" in flags
                or detect_prompt_injection(source) or detect_tool_smuggling(source)):
            return SafetyDecision(False, True, "Prompt-injection risk or unavailable observation",
                                  "HAND_SIDE_EFFECT_REQUIRES_HITL", "write", True)
        return SafetyDecision(True, side_effect_level="write", two_phase_required=True)

    def _is_safe_automation_context(
        self,
        *,
        capability: str,
        parameters: dict[str, Any],
        metadata: dict[str, Any],
        runtime_url: str | None,
    ) -> bool:
        if not bool(metadata.get("automation_mode", False)):
            return False
        if capability.startswith("web."):
            return self._is_safe_web_context(parameters, metadata, runtime_url)
        if capability.startswith("desktop."):
            return self._is_safe_desktop_context(parameters)
        return False

    def _is_safe_web_context(
        self,
        parameters: dict[str, Any],
        metadata: dict[str, Any],
        runtime_url: str | None,
    ) -> bool:
        approved_domains = metadata.get("approved_domains")
        approved_domains = approved_domains if isinstance(approved_domains, list) else []
        approved_domains = [str(item).strip().lower().replace("www.", "") for item in approved_domains if str(item).strip()]
        if not approved_domains:
            return False

        current_url = str(runtime_url or parameters.get("url") or "").strip()
        if not current_url:
            return False
        parsed = urlsplit(current_url if "://" in current_url else f"https://{current_url}")
        host = str(parsed.hostname or "").strip().lower().replace("www.", "")
        if not host:
            return False
        if not any(host == item or host.endswith(f".{item}") for item in approved_domains):
            return False

        route = str(parsed.path or "").strip().lower()
        if route and not any(route.startswith(prefix) for prefix in self._SAFE_WEB_ROUTES):
            return False

        target_text = str(parameters.get("text") or parameters.get("selector") or "").strip().lower()
        if any(token in target_text for token in self._DANGEROUS_CLICK_TOKENS):
            return False
        role = str(parameters.get("role") or "").strip().lower()
        if role and role in self._DANGEROUS_ROLES:
            return False
        if bool(parameters.get("submit", False)):
            return False
        return True

    @staticmethod
    def _is_safe_desktop_context(parameters: dict[str, Any]) -> bool:
        window_handle = parameters.get("window_handle")
        window_pid = parameters.get("window_pid")
        has_scope = window_handle is not None or window_pid is not None
        if not has_scope:
            return False
        if bool(parameters.get("requires_disambiguation", False)):
            return False
        if not bool(parameters.get("target_verified", False)):
            return False
        if not bool(parameters.get("effect_verified", False)):
            return False
        return True

