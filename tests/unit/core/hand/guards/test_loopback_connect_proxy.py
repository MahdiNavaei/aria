"""Loopback CONNECT proxy tests with only synthetic DNS and local sockets."""

import asyncio
import base64
import ipaddress
import socket
from typing import Literal

import pytest

from aria.core.hand.guards.loopback_connect_proxy import LoopbackConnectProxy


def _addrinfo(address: str, port: int):
    parsed = ipaddress.ip_address(address)
    family = socket.AF_INET if parsed.version == 4 else socket.AF_INET6
    sockaddr = (address, port) if family == socket.AF_INET else (address, port, 0, 0)
    return (family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", sockaddr)


def _connect_request(
    token: str | None,
    *,
    target: str = "allowed.example:443",
    host: str | None = None,
    method: str = "CONNECT",
    extra_headers: tuple[str, ...] = (),
) -> bytes:
    headers = [f"Host: {host or target}"]
    if token is not None:
        headers.append(f"Proxy-Authorization: Bearer {token}")
    headers.extend(extra_headers)
    return (
        f"{method} {target} HTTP/1.1\r\n"
        + "".join(f"{header}\r\n" for header in headers)
        + "\r\n"
    ).encode("ascii")


async def _open_and_send(
    proxy: LoopbackConnectProxy,
    request: bytes,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter, bytes]:
    reader, writer = await asyncio.open_connection(*proxy.listen_address)
    writer.write(request)
    await writer.drain()
    response = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=1)
    return reader, writer, response


def _status(response: bytes) -> int:
    return int(response.split(b" ", 2)[1])


async def _close_writer(writer: asyncio.StreamWriter) -> None:
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), timeout=0.5)
    except (TimeoutError, OSError):
        pass


def _basic_header(username: str, password: str) -> str:
    encoded = base64.b64encode(f"{username}:{password}".encode("ascii")).decode("ascii")
    return f"Proxy-Authorization: Basic {encoded}"


@pytest.mark.asyncio
@pytest.mark.parametrize("auth_mode", ["bearer", "basic"])
async def test_authorized_connect_tunnels_bidirectionally_and_half_closes(
    auth_mode: Literal["bearer", "basic"],
) -> None:
    received = []

    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            payload = await reader.read()
            received.append(payload)
            writer.write(b"response:" + payload)
            await writer.drain()
        finally:
            await _close_writer(writer)

    backend_server = await asyncio.start_server(backend, "127.0.0.1", 0)
    backend_port = backend_server.sockets[0].getsockname()[1]
    resolver_calls = []
    connector_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    async def connector(endpoint):
        connector_calls.append(endpoint.sockaddr)
        return await asyncio.open_connection("127.0.0.1", backend_port)

    async def authorize(hostname: str) -> bool:
        return hostname == "allowed.example"

    proxy = LoopbackConnectProxy(
        authorize_host=authorize,
        auth_mode=auth_mode,
        resolver=resolver,
        connector=connector,
        idle_timeout=1,
        max_connection_duration=2,
    )
    address = await proxy.start()
    try:
        assert ipaddress.ip_address(address[0]).is_loopback
        connect_request = (
            _connect_request(None, extra_headers=(_basic_header(*proxy.basic_credentials),))
            if auth_mode == "basic"
            else _connect_request(proxy.auth_token)
        )
        reader, writer, response = await _open_and_send(proxy, connect_request)
        assert _status(response) == 200
        writer.write(b"synthetic payload")
        writer.write_eof()
        await writer.drain()
        response_payload = await asyncio.wait_for(reader.read(), timeout=1)
        assert response_payload == b"response:synthetic payload"
        assert received == [b"synthetic payload"]
        assert resolver_calls == [("allowed.example", 443)]
        assert connector_calls == [("8.8.8.8", 443)]
        await _close_writer(writer)
    finally:
        await proxy.stop()
        backend_server.close()
        await backend_server.wait_closed()


@pytest.mark.asyncio
@pytest.mark.parametrize("token", [None, "Bearer-wrong-token"])
async def test_missing_or_incorrect_auth_is_rejected_before_resolution(token: str | None) -> None:
    resolver_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(authorize_host=authorize, resolver=resolver)
    await proxy.start()
    try:
        request_token = token
        if request_token == "Bearer-wrong-token":
            request_token = "wrong-token"
        _reader, writer, response = await _open_and_send(
            proxy,
            _connect_request(request_token),
        )
        assert _status(response) == 407
        assert resolver_calls == []
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_proxy_without_explicit_allow_policy_never_resolves_or_connects() -> None:
    resolver_calls = []
    connector_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    async def connector(_endpoint):
        connector_calls.append(True)
        raise AssertionError("default-deny policy must stop before connect")

    proxy = LoopbackConnectProxy(resolver=resolver, connector=connector)
    await proxy.start()
    try:
        _reader, writer, response = await _open_and_send(
            proxy,
            _connect_request(proxy.auth_token),
        )
        assert _status(response) == 403
        assert resolver_calls == []
        assert connector_calls == []
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_unauthorized_host_is_rejected_before_resolution() -> None:
    resolver_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    async def authorize(hostname: str) -> bool:
        return hostname == "another.example"

    proxy = LoopbackConnectProxy(authorize_host=authorize, resolver=resolver)
    await proxy.start()
    try:
        _reader, writer, response = await _open_and_send(
            proxy,
            _connect_request(proxy.auth_token),
        )
        assert _status(response) == 403
        assert resolver_calls == []
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answers",
    [
        [_addrinfo("127.0.0.1", 443)],
        [_addrinfo("8.8.8.8", 443), _addrinfo("10.0.0.1", 443)],
        [],
    ],
)
async def test_invalid_dns_answers_never_reach_connector(answers) -> None:  # noqa: ANN001
    connector_calls = []

    async def resolver(_hostname: str, _port: int):
        return answers

    async def connector(_endpoint):
        connector_calls.append(True)
        raise AssertionError("invalid resolution must not connect")

    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(
        authorize_host=authorize,
        resolver=resolver,
        connector=connector,
    )
    await proxy.start()
    try:
        _reader, writer, response = await _open_and_send(
            proxy,
            _connect_request(proxy.auth_token),
        )
        assert _status(response) == 403
        assert connector_calls == []
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("request_bytes", "expected_status"),
    [
        (_connect_request("token", method="GET"), 405),
        (_connect_request("token", target="allowed.example:80"), 400),
        (_connect_request("token", target="user@allowed.example:443"), 400),
        (_connect_request("token", host="other.example:443"), 400),
        (_connect_request("token", extra_headers=("Content-Length: 0",)), 400),
        (
            _connect_request("token").replace(b"Host: ", b"Host: bad\x01"),
            400,
        ),
        (_connect_request("token", target="unbracketed:ipv6:443"), 400),
    ],
)
async def test_malformed_or_non_connect_requests_are_rejected(
    request_bytes: bytes,
    expected_status: int,
) -> None:
    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(authorize_host=authorize)
    await proxy.start()
    try:
        _reader, writer, response = await _open_and_send(proxy, request_bytes)
        assert _status(response) == expected_status
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_bracketed_ipv6_authority_is_accepted_for_policy_and_resolution() -> None:
    resolutions = []

    async def resolver(hostname: str, port: int):
        resolutions.append((hostname, port))
        return [_addrinfo("2606:4700:4700::1111", port)]

    async def authorize(hostname: str) -> bool:
        return hostname == "2606:4700:4700::1111"

    async def connector(_endpoint):
        raise OSError("controlled connector failure")

    proxy = LoopbackConnectProxy(
        authorize_host=authorize,
        resolver=resolver,
        connector=connector,
    )
    await proxy.start()
    try:
        request = _connect_request(
            proxy.auth_token,
            target="[2606:4700:4700::1111]:443",
        )
        _reader, writer, response = await _open_and_send(proxy, request)
        assert _status(response) == 502
        assert resolutions == [("2606:4700:4700::1111", 443)]
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_header_size_and_header_read_timeout_are_bounded() -> None:
    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(authorize_host=authorize, header_timeout=0.05)
    await proxy.start()
    try:
        reader, writer = await asyncio.open_connection(*proxy.listen_address)
        writer.write(b"X" * 9000)
        await writer.drain()
        response = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=1)
        assert _status(response) == 431
        await _close_writer(writer)

        reader, writer = await asyncio.open_connection(*proxy.listen_address)
        response = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=1)
        assert _status(response) == 408
        await _close_writer(writer)
    finally:
        await proxy.stop()


@pytest.mark.asyncio
async def test_connection_limit_and_stop_clean_listener_writers_and_tasks() -> None:
    backend_wait = asyncio.Event()

    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await backend_wait.wait()
        finally:
            await _close_writer(writer)

    backend_server = await asyncio.start_server(backend, "127.0.0.1", 0)
    backend_port = backend_server.sockets[0].getsockname()[1]

    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port)]

    async def connector(_endpoint):
        return await asyncio.open_connection("127.0.0.1", backend_port)

    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(
        authorize_host=authorize,
        resolver=resolver,
        connector=connector,
        max_connections=1,
        max_connection_duration=5,
    )
    address = await proxy.start()
    first_reader, first_writer, first_response = await _open_and_send(
        proxy,
        _connect_request(proxy.auth_token),
    )
    assert _status(first_response) == 200
    _second_reader, second_writer, second_response = await _open_and_send(
        proxy,
        _connect_request(proxy.auth_token),
    )
    assert _status(second_response) == 503
    await _close_writer(second_writer)
    assert proxy.active_connections == 1

    await proxy.stop()
    assert proxy.is_running is False
    assert proxy.active_connections == 0
    assert proxy.handler_count == 0
    assert await asyncio.wait_for(first_reader.read(), timeout=1) == b""
    await _close_writer(first_writer)
    with pytest.raises(OSError):
        await asyncio.open_connection(*address)
    backend_wait.set()
    backend_server.close()
    await backend_server.wait_closed()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("idle_timeout", "max_connection_duration"),
    [(0.05, 1.0), (1.0, 0.05)],
)
async def test_idle_and_total_connection_duration_are_bounded(
    idle_timeout: float,
    max_connection_duration: float,
) -> None:
    async def backend(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await reader.read()
        finally:
            await _close_writer(writer)

    backend_server = await asyncio.start_server(backend, "127.0.0.1", 0)
    backend_port = backend_server.sockets[0].getsockname()[1]

    async def resolver(_hostname: str, port: int):
        return [_addrinfo("8.8.8.8", port)]

    async def connector(_endpoint):
        return await asyncio.open_connection("127.0.0.1", backend_port)

    async def authorize(_hostname: str) -> bool:
        return True

    proxy = LoopbackConnectProxy(
        authorize_host=authorize,
        resolver=resolver,
        connector=connector,
        idle_timeout=idle_timeout,
        max_connection_duration=max_connection_duration,
    )
    await proxy.start()
    try:
        reader, writer, response = await _open_and_send(
            proxy,
            _connect_request(proxy.auth_token),
        )
        assert _status(response) == 200
        assert await asyncio.wait_for(reader.read(), timeout=0.75) == b""
        await _close_writer(writer)
    finally:
        await proxy.stop()
        backend_server.close()
        await backend_server.wait_closed()

@pytest.mark.asyncio
@pytest.mark.parametrize("decision", ["false", 1, None])
async def test_non_boolean_allow_decision_is_denied(decision) -> None:
    resolver_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    proxy = LoopbackConnectProxy(
        authorize_host=lambda _hostname: decision,
        resolver=resolver,
    )
    async with proxy:
        _reader, writer, response = await _open_and_send(
            proxy, _connect_request(proxy.auth_token)
        )
        assert _status(response) == 403
        assert resolver_calls == []
        await _close_writer(writer)


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["missing", "wrong", "bearer", "malformed", "duplicate"])
async def test_basic_proxy_denies_bad_credentials_before_dns(variant: str) -> None:
    resolver_calls = []
    policy_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    def authorize(hostname: str) -> bool:
        policy_calls.append(hostname)
        return True

    async with LoopbackConnectProxy(
        auth_mode="basic", authorize_host=authorize, resolver=resolver
    ) as proxy:
        username, password = proxy.basic_credentials
        if variant == "missing":
            headers = ()
        elif variant == "wrong":
            headers = (_basic_header(username, "incorrect-test-value"),)
        elif variant == "bearer":
            headers = (f"Proxy-Authorization: Bearer {proxy.auth_token}",)
        elif variant == "malformed":
            headers = ("Proxy-Authorization: Basic !!!",)
        else:
            headers = (_basic_header(username, password), _basic_header(username, password))
        _, writer, response = await _open_and_send(proxy, _connect_request(None, extra_headers=headers))
        try:
            assert _status(response) == (400 if variant == "duplicate" else 407)
            assert not resolver_calls
            assert not policy_calls
            assert username.encode() not in response
            assert password.encode() not in response
            if variant != "duplicate":
                assert b'Proxy-Authenticate: Basic realm="ARIA scoped CONNECT"' in response
        finally:
            await _close_writer(writer)


@pytest.mark.asyncio
async def test_default_bearer_proxy_rejects_basic_before_dns() -> None:
    resolver_calls = []

    async def resolver(hostname: str, port: int):
        resolver_calls.append((hostname, port))
        return [_addrinfo("8.8.8.8", port)]

    async with LoopbackConnectProxy(authorize_host=lambda _: True, resolver=resolver) as proxy:
        with pytest.raises(RuntimeError, match="basic_proxy_auth_not_enabled"):
            _ = proxy.basic_credentials
        _, writer, response = await _open_and_send(
            proxy,
            _connect_request(None, extra_headers=(_basic_header("fixture", proxy.auth_token),)),
        )
        try:
            assert _status(response) == 407
            assert b"Proxy-Authenticate:" not in response
            assert not resolver_calls
        finally:
            await _close_writer(writer)


def test_basic_credentials_are_distinct_per_instance() -> None:
    first = LoopbackConnectProxy(auth_mode="basic")
    second = LoopbackConnectProxy(auth_mode="basic")
    assert first.basic_credentials[0] != second.basic_credentials[0]
    assert first.basic_credentials[1] != second.basic_credentials[1]


def test_invalid_proxy_auth_mode_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported_proxy_auth_mode"):
        LoopbackConnectProxy(auth_mode="none")  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_stop_does_not_wait_for_pending_header_timeout() -> None:
    proxy = LoopbackConnectProxy(header_timeout=10)
    await proxy.start()
    address = proxy.listen_address
    reader, writer = await asyncio.open_connection(*address)
    try:
        async def handler_ready() -> None:
            while not proxy.handler_count:
                await asyncio.sleep(0)

        await asyncio.wait_for(handler_ready(), 1)
        await asyncio.wait_for(proxy.stop(), 1)
        assert await asyncio.wait_for(reader.read(), 1) == b""
        assert proxy.handler_count == 0
        with pytest.raises(OSError):
            await asyncio.open_connection(*address)
    finally:
        await _close_writer(writer)
        await proxy.stop()
