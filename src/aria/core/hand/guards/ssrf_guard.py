"""Layered SSRF and local-resource destination guardrails."""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress

from aria.core.hand.guards.url_canonicalizer import CanonicalUrl, UrlCanonicalizer


@dataclass(slots=True, frozen=True)
class SSRFDecision:
    """SSRF validation outcome for one URL."""

    allowed: bool
    reason: str = ""
    blocked_target: str | None = None
    canonical_url: str | None = None
    canonical_host: str | None = None


class SSRFGuard:
    """Block local, metadata, and private network destinations."""

    _BLOCKED_SCHEMES = {"file"}
    _BLOCKED_HOSTS = {
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "::1",
        "169.254.169.254",
        "metadata.google.internal",
    }

    @classmethod
    def evaluate(cls, url: str) -> SSRFDecision:
        """Evaluate one destination URL against SSRF rules."""
        canonical = UrlCanonicalizer.canonicalize(str(url or ""))
        if not canonical.canonical_url:
            return SSRFDecision(allowed=True)
        scheme = canonical.scheme
        host = canonical.host_normalized

        if scheme in cls._BLOCKED_SCHEMES:
            return SSRFDecision(
                allowed=False,
                reason=f"Blocked scheme: {scheme}",
                blocked_target=scheme,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        if host in cls._BLOCKED_HOSTS:
            return SSRFDecision(
                allowed=False,
                reason=f"Blocked local/metadata host: {host}",
                blocked_target=host,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        ip = cls._ip_from_canonical(canonical)

        if ip is not None and (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            return SSRFDecision(
                allowed=False,
                reason=f"Blocked private/internal IP range: {ip}",
                blocked_target=str(ip),
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )
        return SSRFDecision(
            allowed=True,
            canonical_url=canonical.canonical_url,
            canonical_host=canonical.host_normalized,
        )

    @staticmethod
    def _ip_from_canonical(canonical: CanonicalUrl) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
        if canonical.ip:
            try:
                return ipaddress.ip_address(canonical.ip)
            except ValueError:
                return None
        try:
            return ipaddress.ip_address(canonical.host_normalized)
        except ValueError:
            return None
