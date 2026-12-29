"""Runtime domain policy enforcement using source-of-truth URLs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aria.core.hand.guards.ssrf_guard import SSRFGuard
from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer
from aria.core.safety import DomainAction, get_domain_policy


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

    _NETWORK_SCHEMES = {"http", "https"}

    def __init__(self) -> None:
        self._policy = get_domain_policy()

    @staticmethod
    def _is_user_approved_domain(url: str, approved_domains: list[str]) -> bool:
        try:
            host = UrlCanonicalizer.canonicalize(url).host_normalized
        except Exception:
            return False
        host = host.replace("www.", "")
        if not host:
            return False
        normalized = [str(item or "").strip().lower().replace("www.", "") for item in approved_domains]
        normalized = [item for item in normalized if item]
        return any(host == item or host.endswith(f".{item}") for item in normalized)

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
        runtime_url = str(url or "").strip()
        if not runtime_url:
            return DomainDecision(allowed=True)
        canonical = UrlCanonicalizer.canonicalize(runtime_url)

        # Non-network transient pages (e.g. about:blank) are not domain destinations.
        # Keep file:// paths in guarded path so SSRF/lcoal-resource checks can block them.
        if canonical.scheme and canonical.scheme not in self._NETWORK_SCHEMES and canonical.scheme != "file":
            return DomainDecision(
                allowed=True,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )
        if canonical.scheme in self._NETWORK_SCHEMES and not canonical.host_normalized:
            return DomainDecision(
                allowed=True,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        ssrf = SSRFGuard.evaluate(runtime_url)
        if not ssrf.allowed:
            return DomainDecision(
                allowed=False,
                reason=ssrf.reason,
                error_code="runtime_destination_blocked",
                canonical_url=ssrf.canonical_url or canonical.canonical_url,
                canonical_host=ssrf.canonical_host or canonical.host_normalized,
            )

        if self._is_user_approved_domain(canonical.canonical_url, approved_domains):
            return DomainDecision(
                allowed=True,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        policy = self._policy.check(canonical.canonical_url, domain_context)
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
