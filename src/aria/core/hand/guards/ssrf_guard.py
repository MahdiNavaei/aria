"""Layered SSRF and local-resource destination guardrails."""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import re
from urllib.parse import urlsplit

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

    _NETWORK_SCHEMES = {"http", "https"}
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
        raw = str(url or "").strip()
        if raw == "about:blank":
            return SSRFDecision(allowed=True, canonical_url=raw)
        if not raw or any(ord(char) < 32 or ord(char) == 127 for char in raw) or "\\" in raw:
            return SSRFDecision(allowed=False, reason="Invalid or ambiguous URL")
        try:
            canonical = UrlCanonicalizer.canonicalize(raw)
            candidate = raw if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", raw) else "https://" + raw
            parsed = urlsplit(candidate)
            # A malformed port must never be silently discarded by normalization.
            _ = parsed.port
        except (ValueError, UnicodeError):
            return SSRFDecision(allowed=False, reason="Invalid or ambiguous URL")
        scheme = canonical.scheme
        host = canonical.host_normalized

        if scheme not in cls._NETWORK_SCHEMES:
            return SSRFDecision(
                allowed=False,
                reason=f"Blocked scheme: {scheme}",
                blocked_target=scheme,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        if host in cls._BLOCKED_HOSTS or host.endswith((".localhost", ".local", ".internal")):
            return SSRFDecision(
                allowed=False,
                reason=f"Blocked local/metadata host: {host}",
                blocked_target=host,
                canonical_url=canonical.canonical_url,
                canonical_host=canonical.host_normalized,
            )

        if not host or "%" in host:
            return SSRFDecision(allowed=False, reason="Invalid or encoded destination host")
        if parsed.username is not None or parsed.password is not None:
            return SSRFDecision(allowed=False, reason="Credential-bearing URL is forbidden")
        ip = cls._ip_from_canonical(canonical)
        # Browsers interpret numeric final labels as IPv4, including legacy forms.
        # Fail closed if our canonicalizer cannot validate a numeric-looking host.
        if ip is None and (re.fullmatch(r"[0-9]+", host.rsplit(".", 1)[-1]) or re.fullmatch(r"0x[0-9a-f]*", host.rsplit(".", 1)[-1])):
            return SSRFDecision(allowed=False, reason="Invalid numeric destination host")

        if ip is not None and (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or not ip.is_global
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
