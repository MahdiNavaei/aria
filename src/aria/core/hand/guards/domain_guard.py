"""Runtime domain policy enforcement using source-of-truth URLs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aria.config import get_settings
from aria.core.hand.guards.ssrf_guard import SSRFGuard
from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer
from aria.core.safety import DomainAction, get_domain_policy
from aria.core.safety.domain_policy import DomainPolicy
from aria.core.task_scope import active_task_scope, current_task_scope


@dataclass(slots=True, frozen=True)
class DomainDecision:
    """Runtime decision for one post-action URL."""

    allowed: bool
    require_human: bool = False
    reason: str = ""
    error_code: str | None = None
    hitl_request: dict[str, Any] | None = None
    canonical_url: str | None = None
    canonical_host: str | None = None


class RuntimeDomainGuard:
    """Enforce SSRF/local rules and domain policy for runtime URLs."""

    def __init__(self, policy: DomainPolicy | None = None) -> None:
        self._policy = policy if policy is not None else get_domain_policy()

    @staticmethod
    def _is_user_approved_domain(url: str, approved_domains: list[str]) -> bool:
        try:
            host = UrlCanonicalizer.canonicalize(url).host_normalized
        except Exception:
            return False
        if not host:
            return False
        normalized = [str(item or "").strip().lower().rstrip(".") for item in approved_domains]
        normalized = [item for item in normalized if item]
        return any(host == item or host.endswith(f".{item}") for item in normalized)

    @staticmethod
    def _review_destination(
        canonical: Any, reason: str, capability: str, session_id: str, step_id: str,
    ) -> DomainDecision:
        return DomainDecision(
            allowed=False,
            require_human=True,
            reason=reason,
            error_code="runtime_domain_requires_human",
            hitl_request={
                "request_id": f"runtime_domain_{session_id}_{step_id}",
                "reason": "runtime_domain_requires_human",
                "context": {
                    "url": canonical.canonical_url,
                    "domain": canonical.host_normalized,
                    "capability": capability,
                },
                "timeout_seconds": 300,
            },
            canonical_url=canonical.canonical_url,
            canonical_host=canonical.host_normalized,
        )

    def evaluate(
        self,
        *,
        url: str | None,
        capability: str,
        domain_context: str,
        approved_domains: list[str],
        session_id: str,
        step_id: str,
    ) -> DomainDecision:
        """Evaluate runtime URL after a potentially navigating action."""
        if not str(capability).startswith("web."):
            return DomainDecision(allowed=True)
        scope = current_task_scope()
        if scope is not None and (scope.session_id != session_id or active_task_scope(session_id) is not scope):
            return DomainDecision(allowed=False, reason="Task runtime scope is not active", error_code="runtime_scope_invalid")
        runtime_url = str(url or "").strip()
        if not runtime_url:
            if scope is not None:
                return DomainDecision(allowed=False, reason="No verified runtime destination", error_code="runtime_destination_missing")
            return DomainDecision(allowed=True)
        ssrf = SSRFGuard.evaluate(runtime_url)
        if not ssrf.allowed:
            return DomainDecision(
                allowed=False,
                reason=ssrf.reason,
                error_code="runtime_destination_blocked",
                canonical_url=ssrf.canonical_url,
                canonical_host=ssrf.canonical_host,
            )
        canonical = UrlCanonicalizer.canonicalize(runtime_url)
        if canonical.canonical_url == "about:blank":
            return DomainDecision(allowed=True, canonical_url=canonical.canonical_url)

        policy = self._policy.check(canonical.canonical_url, domain_context)
        # A session scope can narrow authority, never override an explicitly
        # blocked host, a persistent block decision or a read-only domain.
        if policy.action == DomainAction.BLOCK and policy.matched_rule is not None:
            return DomainDecision(
                allowed=False, reason=policy.reason, error_code="runtime_domain_blocked",
                canonical_url=canonical.canonical_url, canonical_host=canonical.host_normalized,
            )
        if policy.action == DomainAction.READ_ONLY and capability not in {
            "web.navigate", "web.extract", "web.screenshot", "web.scroll", "web.wait",
        }:
            return DomainDecision(
                allowed=False, reason="Domain is read-only for this action",
                error_code="runtime_domain_blocked",
                canonical_url=canonical.canonical_url, canonical_host=canonical.host_normalized,
            )
        if approved_domains or scope is not None:
            if approved_domains and not self._is_user_approved_domain(canonical.canonical_url, approved_domains):
                return self._review_destination(
                    canonical, "Destination is outside the approved session scope",
                    capability, session_id, step_id,
                )
            # Scope supplied by the session does not expand the configured
            # global allowlist, except an existing explicit runtime allow decision.
            global_domains = list(get_settings().policy_wall.allowlist.domains or [])
            global_allowed = self._is_user_approved_domain(canonical.canonical_url, global_domains)
            if not global_allowed and policy.matched_rule != "runtime_allowlist":
                return self._review_destination(
                    canonical, "Destination needs a trusted server or exact principal allowlist decision",
                    capability, session_id, step_id,
                )
            if policy.action != DomainAction.REQUIRE_HUMAN:
                return DomainDecision(
                    allowed=True,
                    canonical_url=canonical.canonical_url,
                    canonical_host=canonical.host_normalized,
                )

        if policy.action == DomainAction.REQUIRE_HUMAN:
            request = {
                "request_id": f"runtime_domain_{session_id}_{step_id}",
                "reason": "runtime_domain_requires_human",
                "context": {
                    "url": canonical.canonical_url,
                    "domain": policy.domain,
                    "matched_rule": policy.matched_rule,
                    "capability": capability,
                },
                "timeout_seconds": 300,
            }
            return DomainDecision(
                allowed=False,
                require_human=True,
                reason=policy.reason,
                error_code="runtime_domain_requires_human",
                hitl_request=request,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )
        if not policy.allowed:
            return DomainDecision(
                allowed=False,
                reason=policy.reason,
                error_code="runtime_domain_blocked",
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )
        return DomainDecision(
            allowed=True,
            canonical_url=canonical.canonical_url,
            canonical_host=canonical.host_normalized,
        )
