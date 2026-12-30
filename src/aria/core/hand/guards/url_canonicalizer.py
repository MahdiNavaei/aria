"""Canonical URL parsing for consistent security policy checks."""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import re
from urllib.parse import SplitResult, urlsplit, urlunsplit


_DEC_IP_RE = re.compile(r"^[0-9]+$")


@dataclass(slots=True, frozen=True)
class CanonicalUrl:
    """Canonicalized URL output used by SSRF/domain guards."""

    raw: str
    canonical_url: str
    scheme: str
    host: str
    port: int | None
    host_ascii: str
    host_normalized: str
    ip: str | None


class UrlCanonicalizer:
    """Parse URL once and normalize scheme/host/port deterministically."""

    _DEFAULT_PORTS = {
        "http": 80,
        "https": 443,
    }

    @classmethod
    def canonicalize(cls, url: str) -> CanonicalUrl:
        raw = str(url or "").strip()
        has_explicit_scheme = bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw))
        candidate = raw if ("://" in raw or has_explicit_scheme) else f"https://{raw}"
        parsed = urlsplit(candidate)
        scheme = str(parsed.scheme or "").strip().lower()
        hostname = str(parsed.hostname or "").strip()
        host_ascii = cls._to_ascii_host(hostname)
        host_normalized, ip = cls._normalize_host(host_ascii)
        try:
            port = parsed.port
        except ValueError:
            port = None
        default_port = cls._DEFAULT_PORTS.get(scheme)
        normalized_port = port if port not in {None, default_port} else None

        netloc = host_normalized
        if ":" in host_normalized and not host_normalized.startswith("["):
            netloc = f"[{host_normalized}]"
        if normalized_port is not None:
            netloc = f"{netloc}:{normalized_port}"

        rebuilt = urlunsplit(
            SplitResult(
                scheme=scheme,
                netloc=netloc,
                path=parsed.path or "",
                query=parsed.query or "",
                fragment=parsed.fragment or "",
            ),
        )
        return CanonicalUrl(
            raw=raw,
            canonical_url=rebuilt,
            scheme=scheme,
            host=hostname,
            port=normalized_port,
            host_ascii=host_ascii,
            host_normalized=host_normalized,
            ip=ip,
        )

    @staticmethod
    def _to_ascii_host(host: str) -> str:
        value = str(host or "").strip()
        if not value:
            return ""
        try:
            return value.encode("idna").decode("ascii").lower()
        except Exception:  # noqa: BLE001
            return value.lower()

    @classmethod
    def _normalize_host(cls, host_ascii: str) -> tuple[str, str | None]:
        candidate = str(host_ascii or "").strip().lower().rstrip(".")
        if not candidate:
            return "", None

        legacy = cls._parse_legacy_ipv4(candidate)
        if legacy is not None:
            return legacy, legacy

        try:
            ip = ipaddress.ip_address(candidate)
            normalized = ip.compressed.lower()
            return normalized, normalized
        except ValueError:
            return candidate, None

    @staticmethod
    def _parse_legacy_ipv4(host_ascii: str) -> str | None:
        """Normalize WHATWG-style decimal, hex, octal and shortened IPv4."""
        parts = str(host_ascii or "").strip().lower().rstrip(".").split(".")
        if not 1 <= len(parts) <= 4 or any(not part for part in parts):
            return None
        numbers = []
        for part in parts:
            try:
                if part.startswith("0x"):
                    digits = part[2:] or "0"
                    if not re.fullmatch(r"[0-9a-f]+", digits):
                        return None
                    number = int(digits, 16)
                elif len(part) > 1 and part.startswith("0"):
                    if not re.fullmatch(r"[0-7]+", part):
                        return None
                    number = int(part, 8)
                elif _DEC_IP_RE.fullmatch(part):
                    number = int(part, 10)
                else:
                    return None
            except ValueError:
                return None
            numbers.append(number)
        if any(number > 255 for number in numbers[:-1]):
            return None
        if numbers[-1] >= 256 ** (5 - len(parts)):
            return None
        value = numbers[-1] + sum(number << (8 * (3 - index)) for index, number in enumerate(numbers[:-1]))
        return str(ipaddress.IPv4Address(value))
