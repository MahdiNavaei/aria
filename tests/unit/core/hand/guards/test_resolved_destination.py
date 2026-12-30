"""Tests for the isolated one-shot numeric destination resolver."""

import asyncio
import ipaddress
import socket

import pytest

from aria.core.hand.guards import resolved_destination
from aria.core.hand.guards.resolved_destination import (
    DestinationConnectionError,
    DestinationResolutionError,
    NumericEndpoint,
    resolve_destination,
)


def _addrinfo(address: str, port: int, *, family: int | None = None):
    parsed = ipaddress.ip_address(address)
    selected_family = family or (socket.AF_INET if parsed.version == 4 else socket.AF_INET6)
    if selected_family == socket.AF_INET:
        sockaddr = (address, port)
    else:
        sockaddr = (address, port, 0, 0)
    return (selected_family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", sockaddr)


@pytest.mark.asyncio
async def test_explicit_url_is_canonicalized_and_resolved_once() -> None:
    calls = []

    async def resolver(hostname: str, port: int):
        calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    destination = await resolve_destination(
        "https://Example.COM:8443/path?q=1",
        resolver=resolver,
        timeout=0.2,
    )

    assert calls == [("example.com", 8443)]
    assert destination.scheme == "https"
    assert destination.hostname == "example.com"
    assert destination.port == 8443
    assert destination.endpoints == (NumericEndpoint(socket.AF_INET, "8.8.8.8", 8443),)


@pytest.mark.asyncio
async def test_mixed_public_and_private_answers_fail_as_a_whole() -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port), _addrinfo("10.1.2.3", port)]

    with pytest.raises(DestinationResolutionError, match="unusable_resolver_answer"):
        await resolve_destination("https://example.com/", resolver=resolver)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.2.3.4",
        "172.16.5.6",
        "192.168.1.1",
        "169.254.1.2",
        "0.0.0.0",
        "::1",
        "fc00::1",
        "fe80::1",
        "::ffff:10.0.0.1",
        "2001:0000:4136:e378:8000:63bf:3fff:fdd2",
        "2002:0808:0808::1",
        "64:ff9b::808:808",
        "2606:4700:4700::1111%eth0",
    ],
)
async def test_non_global_answers_are_rejected(address: str) -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo(address, port)]

    with pytest.raises(DestinationResolutionError):
        await resolve_destination("https://example.com/", resolver=resolver)


@pytest.mark.asyncio
async def test_public_ipv4_and_ipv6_answers_keep_their_socket_families() -> None:
    async def resolver(_hostname: str, port: int):
        return [
            _addrinfo("8.8.8.8", port, family=socket.AF_INET),
            _addrinfo("2606:4700:4700::1111", port, family=socket.AF_INET6),
        ]

    destination = await resolve_destination("https://example.com/", resolver=resolver)

    assert [item.family for item in destination.endpoints] == [socket.AF_INET, socket.AF_INET6]
    assert destination.endpoints[0].sockaddr == ("8.8.8.8", 443)
    assert destination.endpoints[1].sockaddr == ("2606:4700:4700::1111", 443, 0, 0)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answers",
    [
        [],
        [("not-an-addrinfo-record",)],
        [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("8.8.8.8", 80))],
        [(socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("8.8.8.8", 443, 0, 0))],
        [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("8.8.8.8", 444))],
    ],
)
async def test_empty_or_malformed_resolver_answers_fail_closed(answers) -> None:  # noqa: ANN001
    async def resolver(_hostname: str, _port: int):
        return answers

    with pytest.raises(DestinationResolutionError):
        await resolve_destination("https://example.com/", resolver=resolver)


@pytest.mark.asyncio
async def test_ssrf_denial_and_non_explicit_schemes_skip_resolution() -> None:
    calls = []

    async def resolver(hostname: str, port: int):
        calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    with pytest.raises(DestinationResolutionError):
        await resolve_destination("http://127.0.0.1/", resolver=resolver)
    with pytest.raises(DestinationResolutionError, match="explicit_http_or_https_url_required"):
        await resolve_destination("example.com/", resolver=resolver)
    with pytest.raises(DestinationResolutionError, match="explicit_http_or_https_url_required"):
        await resolve_destination("ftp://example.com/file", resolver=resolver)

    assert calls == []


@pytest.mark.asyncio
async def test_explicit_zero_port_is_rejected_before_resolution() -> None:
    calls = []

    async def resolver(hostname: str, port: int):
        calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    with pytest.raises(DestinationResolutionError, match="invalid_destination_port"):
        await resolve_destination("https://example.com:0/", resolver=resolver)
    assert calls == []


@pytest.mark.asyncio
async def test_canonical_authority_must_match_original_url(monkeypatch) -> None:  # noqa: ANN001
    from types import SimpleNamespace

    calls = []

    async def resolver(hostname: str, port: int):
        calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    monkeypatch.setattr(
        resolved_destination.SSRFGuard,
        "evaluate",
        lambda _url: SimpleNamespace(
            allowed=True,
            canonical_url="https://other.example/",
            canonical_host="other.example",
        ),
    )
    with pytest.raises(DestinationResolutionError, match="canonical_authority_mismatch"):
        await resolve_destination("https://example.com/", resolver=resolver)
    assert calls == []


@pytest.mark.asyncio
async def test_resolver_answer_count_is_bounded() -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port) for _ in range(65)]

    with pytest.raises(DestinationResolutionError, match="too_many_resolver_answers"):
        await resolve_destination("https://example.com/", resolver=resolver)


@pytest.mark.asyncio
async def test_resolution_timeout_is_bounded() -> None:
    async def resolver(_hostname: str, _port: int):
        await asyncio.sleep(1)
        return []

    with pytest.raises(DestinationResolutionError, match="resolution_timeout"):
        await resolve_destination("https://example.com/", resolver=resolver, timeout=0.01)


@pytest.mark.asyncio
async def test_resolution_cancellation_propagates() -> None:
    started = asyncio.Event()
    cancelled = asyncio.Event()

    async def resolver(_hostname: str, _port: int):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    task = asyncio.create_task(
        resolve_destination("https://example.com/", resolver=resolver, timeout=5),
    )
    await started.wait()
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task
    assert cancelled.is_set()


@pytest.mark.asyncio
async def test_numeric_connector_uses_answer_without_second_resolution(
    monkeypatch,
) -> None:  # noqa: ANN001
    resolver_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        if len(resolver_calls) == 1:
            return [_addrinfo("8.8.8.8", port)]
        # A second lookup would simulate a rebinding answer and must never occur.
        return [_addrinfo("127.0.0.1", port)]

    destination = await resolve_destination("http://example.com:8080/", resolver=resolver)
    connected = []

    class _FakeSocket:
        def __init__(self, family: int, socktype: int, proto: int) -> None:
            self.family = family
            self.socktype = socktype
            self.proto = proto
            self.closed = False

        def setblocking(self, _enabled: bool) -> None:
            return None

        def close(self) -> None:
            self.closed = True

    def fake_socket(family: int, socktype: int, proto: int):
        return _FakeSocket(family, socktype, proto)

    async def fake_sock_connect(sock, sockaddr):  # noqa: ANN001
        connected.append((sock.family, sockaddr))

    async def fake_open_connection(**kwargs):
        assert isinstance(kwargs["sock"], _FakeSocket)
        return "reader", "writer"

    loop = asyncio.get_running_loop()
    monkeypatch.setattr(resolved_destination.socket, "socket", fake_socket)
    monkeypatch.setattr(loop, "sock_connect", fake_sock_connect)
    monkeypatch.setattr(resolved_destination.asyncio, "open_connection", fake_open_connection)

    result = await destination.connect(timeout=0.2)

    assert result == ("reader", "writer")
    assert resolver_calls == [("example.com", 8080)]
    assert connected == [(socket.AF_INET, ("8.8.8.8", 8080))]


@pytest.mark.asyncio
async def test_injected_connector_receives_only_validated_numeric_endpoint() -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo("2606:4700:4700::1111", port, family=socket.AF_INET6)]

    destination = await resolve_destination("https://example.com/", resolver=resolver)
    received = []

    async def connector(endpoint: NumericEndpoint, tls_server_name: str | None):
        received.append((endpoint, tls_server_name))
        return "connected"

    assert await destination.connect(connector=connector, timeout=0.2) == "connected"
    assert received == [
        (NumericEndpoint(socket.AF_INET6, "2606:4700:4700::1111", 443), "example.com"),
    ]


@pytest.mark.asyncio
async def test_connection_deadline_is_shared_across_numeric_endpoints() -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port), _addrinfo("1.1.1.1", port)]

    destination = await resolve_destination("http://example.com/", resolver=resolver)
    connector_calls = []

    async def slow_connector(endpoint: NumericEndpoint, _tls_server_name: str | None):
        connector_calls.append(endpoint.address)
        await asyncio.sleep(1)

    with pytest.raises(DestinationConnectionError, match="validated_endpoints_unavailable"):
        await destination.connect(connector=slow_connector, timeout=0.02)
    assert len(connector_calls) == 1


@pytest.mark.asyncio
async def test_connection_cancellation_propagates() -> None:
    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port)]

    destination = await resolve_destination("https://example.com/", resolver=resolver)
    started = asyncio.Event()

    async def blocking_connector(_endpoint: NumericEndpoint, _tls_server_name: str | None):
        started.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(destination.connect(connector=blocking_connector, timeout=5))
    await started.wait()
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task


def test_manually_constructed_destination_cannot_change_endpoint_port_or_authority() -> None:
    from aria.core.hand.guards.resolved_destination import ResolvedDestination

    good = NumericEndpoint(socket.AF_INET, "8.8.8.8", 443)
    wrong = NumericEndpoint(socket.AF_INET, "8.8.8.8", 80)
    for hostname, endpoints in [
        ("other.example", (good,)),
        ("example.com", (wrong,)),
        ("example.com", [good]),
    ]:
        with pytest.raises(DestinationResolutionError, match="invalid_resolved_destination"):
            ResolvedDestination("https://example.com/", "https", hostname, 443, endpoints)


@pytest.mark.asyncio
async def test_non_tcp_resolver_answer_fails_closed() -> None:
    async def resolver(_hostname: str, port: int):
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_UDP, "", ("8.8.8.8", port))]

    with pytest.raises(DestinationResolutionError, match="malformed_resolver_answer"):
        await resolve_destination("https://example.com/", resolver=resolver)
