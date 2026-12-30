"""One-shot DNS resolution and numeric-endpoint connection primitive.

This module is intentionally not wired into browser, desktop, or CLI execution.
It validates a destination after policy authorization and provides a socket
connector that uses only the validated numeric endpoints.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
import ipaddress
import math
import socket
import ssl
from typing import Any, TypeVar
from urllib.parse import urlsplit

from aria.core.hand.guards import SSRFGuard
from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer

_AddressInfo = tuple[int, int, int, str, tuple[Any, ...]]
_Resolver = Callable[[str, int], Awaitable[Sequence[_AddressInfo]]]
_MAX_RESOLVER_ANSWERS = 64
_NAT64_NETWORKS = (
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
)
_T = TypeVar("_T")
_Connector = Callable[["NumericEndpoint", str | None], Awaitable[_T]]


class DestinationResolutionError(ValueError):
    """Raised when URL or resolver output cannot be validated safely."""


class DestinationConnectionError(ConnectionError):
    """Raised when every previously validated numeric endpoint fails."""


def _is_globally_routable(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(address, ipaddress.IPv6Address):
        if (
            address.scope_id is not None
            or address.teredo is not None
            or address.sixtofour is not None
            or any(address in network for network in _NAT64_NETWORKS)
        ):
            return False
    effective = address.ipv4_mapped if isinstance(address, ipaddress.IPv6Address) else None
    candidate = effective or address
    return bool(
        candidate.is_global
        and not candidate.is_private
        and not candidate.is_loopback
        and not candidate.is_link_local
        and not candidate.is_reserved
        and not candidate.is_multicast
        and not candidate.is_unspecified
    )


@dataclass(frozen=True, slots=True)
class NumericEndpoint:
    """Immutable, validated socket endpoint containing a numeric IP only."""

    family: int
    address: str
    port: int
    flowinfo: int = 0
    scope_id: int = 0

    def __post_init__(self) -> None:
        if self.family not in {socket.AF_INET, socket.AF_INET6}:
            raise ValueError("unsupported_address_family")
        if (
            isinstance(self.port, bool)
            or not isinstance(self.port, int)
            or not 1 <= self.port <= 65535
        ):
            raise ValueError("invalid_endpoint_port")
        try:
            parsed = ipaddress.ip_address(self.address)
        except ValueError as exc:
            raise ValueError("invalid_numeric_endpoint") from exc
        if (self.family == socket.AF_INET and parsed.version != 4) or (
            self.family == socket.AF_INET6 and parsed.version != 6
        ):
            raise ValueError("endpoint_family_mismatch")
        if self.address != parsed.compressed.lower() or not _is_globally_routable(parsed):
            raise ValueError("endpoint_not_globally_routable")
        if (
            isinstance(self.flowinfo, bool)
            or not isinstance(self.flowinfo, int)
            or not 0 <= self.flowinfo <= 0xFFFFF
        ):
            raise ValueError("invalid_ipv6_flowinfo")
        if (
            isinstance(self.scope_id, bool)
            or not isinstance(self.scope_id, int)
            or self.scope_id != 0
        ):
            raise ValueError("invalid_ipv6_scope")

    @property
    def sockaddr(self) -> tuple[Any, ...]:
        """Return the numeric sockaddr used by socket.connect, without DNS."""
        if self.family == socket.AF_INET:
            return (self.address, self.port)
        return (self.address, self.port, self.flowinfo, self.scope_id)


@dataclass(frozen=True, slots=True)
class ResolvedDestination:
    """Canonical URL and complete immutable set of validated numeric answers."""

    url: str
    scheme: str
    hostname: str
    port: int
    endpoints: tuple[NumericEndpoint, ...]

    def __post_init__(self) -> None:
        """Reject inconsistent or manually forged endpoint authority."""
        if self.scheme not in {"http", "https"} or not isinstance(self.endpoints, tuple):
            raise DestinationResolutionError("invalid_resolved_destination")
        if (
            isinstance(self.port, bool)
            or not isinstance(self.port, int)
            or not 1 <= self.port <= 65535
            or not self.endpoints
            or len(self.endpoints) > _MAX_RESOLVER_ANSWERS
        ):
            raise DestinationResolutionError("invalid_resolved_destination")
        decision = SSRFGuard.evaluate(self.url)
        if not decision.allowed or decision.canonical_url != self.url:
            raise DestinationResolutionError("invalid_resolved_destination")
        parts = urlsplit(self.url)
        port = parts.port if parts.port is not None else (443 if self.scheme == "https" else 80)
        if (
            parts.scheme != self.scheme
            or decision.canonical_host != self.hostname
            or parts.hostname != self.hostname
            or port != self.port
        ):
            raise DestinationResolutionError("invalid_resolved_destination")
        if any(
            type(endpoint) is not NumericEndpoint or endpoint.port != self.port
            for endpoint in self.endpoints
        ):
            raise DestinationResolutionError("invalid_resolved_destination")

    async def connect(
        self,
        *,
        timeout: float = 5.0,
        connector: _Connector[Any] | None = None,
    ) -> Any:
        """Connect to one stored numeric endpoint without resolving hostname again.

        An injected connector receives only a validated NumericEndpoint and the
        TLS server name. The built-in connector creates a socket for that
        endpoint's family and calls sock_connect with its numeric sockaddr.
        """
        _validate_timeout(timeout, "connection")
        if not self.endpoints:
            raise DestinationConnectionError("no_validated_endpoints")
        server_name = self.hostname if self.scheme == "https" else None
        failures: list[Exception] = []
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        for endpoint in self.endpoints:
            remaining = deadline - loop.time()
            if remaining <= 0:
                break
            try:
                operation = (
                    connector(endpoint, server_name)
                    if connector is not None
                    else _connect_numeric_endpoint(endpoint, server_name=server_name)
                )
                return await asyncio.wait_for(operation, timeout=remaining)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                failures.append(exc)
        cause = failures[-1] if failures else TimeoutError("connection_deadline_elapsed")
        raise DestinationConnectionError("validated_endpoints_unavailable") from cause


def _validate_timeout(timeout: float, operation: str) -> None:
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise DestinationResolutionError(f"invalid_{operation}_timeout")


async def _system_getaddrinfo(hostname: str, port: int) -> list[_AddressInfo]:
    loop = asyncio.get_running_loop()
    return await loop.getaddrinfo(
        hostname,
        port,
        family=socket.AF_UNSPEC,
        type=socket.SOCK_STREAM,
        proto=socket.IPPROTO_TCP,
    )


def _parse_addrinfo(record: _AddressInfo, *, expected_port: int) -> NumericEndpoint:
    if not isinstance(record, tuple) or len(record) != 5:
        raise DestinationResolutionError("malformed_resolver_answer")
    family, socktype, proto, _canonname, sockaddr = record
    if (
        family not in {socket.AF_INET, socket.AF_INET6}
        or socktype != socket.SOCK_STREAM
        or proto != socket.IPPROTO_TCP
    ):
        raise DestinationResolutionError("malformed_resolver_answer")
    expected_length = 2 if family == socket.AF_INET else 4
    if not isinstance(sockaddr, tuple) or len(sockaddr) != expected_length:
        raise DestinationResolutionError("malformed_resolver_answer")
    raw_address, raw_port = sockaddr[0], sockaddr[1]
    if (
        not isinstance(raw_address, str)
        or isinstance(raw_port, bool)
        or not isinstance(raw_port, int)
    ):
        raise DestinationResolutionError("malformed_resolver_answer")
    if raw_port != expected_port:
        raise DestinationResolutionError("malformed_resolver_answer")
    flowinfo = 0
    scope_id = 0
    if family == socket.AF_INET6:
        flowinfo, scope_id = sockaddr[2], sockaddr[3]
        if (
            isinstance(flowinfo, bool)
            or not isinstance(flowinfo, int)
            or isinstance(scope_id, bool)
            or not isinstance(scope_id, int)
        ):
            raise DestinationResolutionError("malformed_resolver_answer")
    try:
        address = ipaddress.ip_address(raw_address)
        if (family == socket.AF_INET and address.version != 4) or (
            family == socket.AF_INET6 and address.version != 6
        ):
            raise ValueError("family mismatch")
        return NumericEndpoint(
            family=family,
            address=address.compressed.lower(),
            port=raw_port,
            flowinfo=flowinfo,
            scope_id=scope_id,
        )
    except (TypeError, ValueError) as exc:
        raise DestinationResolutionError("unusable_resolver_answer") from exc


async def resolve_destination(
    url: str,
    *,
    resolver: _Resolver | None = None,
    timeout: float = 2.0,
) -> ResolvedDestination:
    """Validate an explicit HTTP(S) URL and resolve it exactly once.

    This is a destination-safety primitive, not a domain authorization policy
    or a network sandbox. Call only after the caller's policy has authorized
    the URL. Every DNS answer must be globally routable; mixed results fail.
    """
    _validate_timeout(timeout, "resolution")
    raw_url = str(url or "").strip()
    try:
        raw_parts = urlsplit(raw_url)
    except ValueError as exc:
        raise DestinationResolutionError("invalid_destination_url") from exc
    scheme = raw_parts.scheme.lower()
    if scheme not in {"http", "https"} or not raw_parts.netloc or not raw_parts.hostname:
        raise DestinationResolutionError("explicit_http_or_https_url_required")
    try:
        explicit_port = raw_parts.port
    except ValueError as exc:
        raise DestinationResolutionError("invalid_destination_port") from exc
    if explicit_port is not None and not 1 <= explicit_port <= 65535:
        raise DestinationResolutionError("invalid_destination_port")

    decision = SSRFGuard.evaluate(raw_url)
    if not decision.allowed or not decision.canonical_url or not decision.canonical_host:
        raise DestinationResolutionError("destination_blocked_by_ssrf_guard")
    try:
        canonical = urlsplit(decision.canonical_url)
        canonical_scheme = canonical.scheme.lower()
        canonical_host = canonical.hostname or ""
        original_host = UrlCanonicalizer.canonicalize(raw_url).host_normalized
        default_port = 443 if scheme == "https" else 80
        expected_port = explicit_port if explicit_port is not None else default_port
        canonical_port = canonical.port if canonical.port is not None else default_port
    except ValueError as exc:
        raise DestinationResolutionError("invalid_canonical_destination") from exc
    if (
        canonical_scheme != scheme
        or not canonical_host
        or decision.canonical_host != original_host
        or canonical_host != original_host
        or canonical_port != expected_port
        or not 1 <= canonical_port <= 65535
    ):
        raise DestinationResolutionError("canonical_authority_mismatch")
    host = original_host
    port = canonical_port

    resolve = resolver or _system_getaddrinfo
    try:
        records = await asyncio.wait_for(resolve(host, port), timeout=timeout)
        if not isinstance(records, (list, tuple)):
            raise DestinationResolutionError("malformed_resolver_answer")
        if len(records) > _MAX_RESOLVER_ANSWERS:
            raise DestinationResolutionError("too_many_resolver_answers")
        answers = records
    except asyncio.CancelledError:
        raise
    except DestinationResolutionError:
        raise
    except TimeoutError as exc:
        raise DestinationResolutionError("resolution_timeout") from exc
    except Exception as exc:  # noqa: BLE001
        raise DestinationResolutionError("resolution_failed") from exc
    if not answers:
        raise DestinationResolutionError("empty_resolver_answer")

    endpoints: list[NumericEndpoint] = []
    seen: set[tuple[int, str, int, int, int]] = set()
    try:
        for record in answers:
            endpoint = _parse_addrinfo(record, expected_port=port)
            key = (
                endpoint.family,
                endpoint.address,
                endpoint.port,
                endpoint.flowinfo,
                endpoint.scope_id,
            )
            if key not in seen:
                seen.add(key)
                endpoints.append(endpoint)
    except DestinationResolutionError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DestinationResolutionError("malformed_resolver_answer") from exc
    if not endpoints:
        raise DestinationResolutionError("empty_resolver_answer")

    return ResolvedDestination(
        url=decision.canonical_url,
        scheme=canonical_scheme,
        hostname=host,
        port=port,
        endpoints=tuple(endpoints),
    )


async def _connect_numeric_endpoint(
    endpoint: NumericEndpoint,
    *,
    server_name: str | None,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Open a socket directly to one numeric sockaddr; never invoke DNS."""
    sock = socket.socket(endpoint.family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
    try:
        sock.setblocking(False)
        await asyncio.get_running_loop().sock_connect(sock, endpoint.sockaddr)
        if server_name is None:
            return await asyncio.open_connection(sock=sock)
        return await asyncio.open_connection(
            sock=sock,
            ssl=ssl.create_default_context(),
            server_hostname=server_name,
        )
    except BaseException:
        sock.close()
        raise
