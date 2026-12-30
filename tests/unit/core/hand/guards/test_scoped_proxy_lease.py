"""Scope ownership and local listener lifetime tests; no external traffic."""

import asyncio
import base64
import socket
from urllib.parse import urlsplit

import pytest

from aria.core.hand.guards.loopback_connect_proxy import LoopbackConnectProxy
from aria.core.hand.guards.scoped_proxy_lease import task_scoped_connect_proxy
from aria.core.task_scope import task_runtime_scope


def _proxy_address(settings: dict[str, str]) -> tuple[str, int]:
    parsed = urlsplit(settings["server"])
    assert parsed.hostname is not None and parsed.port is not None
    return parsed.hostname, parsed.port


async def _connect(settings: dict[str, str], hostname: str) -> int:
    reader, writer = await asyncio.open_connection(*_proxy_address(settings))
    encoded = base64.b64encode(f"{settings['username']}:{settings['password']}".encode()).decode()
    try:
        writer.write(
            f"CONNECT {hostname}:443 HTTP/1.1\r\nHost: {hostname}:443\r\nProxy-Authorization: Basic {encoded}\r\n\r\n".encode(
                "ascii"
            )
        )
        await writer.drain()
        response = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 2)
        return int(response.split(b" ", 2)[1])
    finally:
        writer.close()
        await writer.wait_closed()


@pytest.mark.asyncio
async def test_missing_scope_cannot_open_lease() -> None:
    with pytest.raises(RuntimeError, match="task_proxy_scope_required"):
        async with task_scoped_connect_proxy(frozenset({"allowed.example"})):
            pytest.fail("opened without scope")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "hosts",
    [
        frozenset(),
        frozenset({"*.example"}),
        frozenset({"https://allowed.example"}),
        frozenset({"8.8.8.8"}),
        frozenset({"127.1"}),
        frozenset({"metadata.google.internal"}),
        frozenset({"localhost"}),
        frozenset({"UPPER.example"}),
        frozenset({"allowed.example."}),
        frozenset({"bad..example"}),
        frozenset({"host.local"}),
        frozenset({"example.123"}),
    ],
)
async def test_invalid_or_noncanonical_hosts_cannot_open(hosts) -> None:
    async with task_runtime_scope("invalid-host-task", "user"):
        with pytest.raises(ValueError):
            async with task_scoped_connect_proxy(hosts):
                pytest.fail("invalid allowlist opened listener")


@pytest.mark.asyncio
async def test_two_independent_scopes_and_exact_host_authority() -> None:
    ready = asyncio.Event()
    other_ready = asyncio.Event()
    holder = {}
    resolved = []
    connected = []

    async def backend(reader, writer):
        try:
            await reader.read()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(backend, "127.0.0.1", 0)
    backend_port = server.sockets[0].getsockname()[1]

    async def resolver(hostname, port):
        resolved.append(hostname)
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("8.8.8.8", port))]

    async def connector(endpoint):
        connected.append(endpoint.sockaddr)
        return await asyncio.open_connection("127.0.0.1", backend_port)

    async def owner_a():
        async with task_runtime_scope("scope-a", "user-a"):
            async with task_scoped_connect_proxy(
                frozenset({"allowed.example"}), resolver=resolver, connector=connector
            ) as lease:
                holder["a"] = lease
                holder["a_settings"] = lease.browser_proxy_settings()
                ready.set()
                await other_ready.wait()
                assert await _connect(holder["a_settings"], "allowed.example") == 200
                assert await _connect(holder["a_settings"], "sub.allowed.example") == 403
                assert await _connect(holder["a_settings"], "denied.example") == 403
                with pytest.raises(RuntimeError, match="task_proxy_lease_already_active"):
                    async with task_scoped_connect_proxy(frozenset({"allowed.example"})):
                        pytest.fail("second lease opened")

    async def owner_b():
        await ready.wait()
        async with task_runtime_scope("scope-b", "user-b"):
            async with task_scoped_connect_proxy(
                frozenset({"other.example"}), resolver=resolver, connector=connector
            ) as lease:
                holder["b"] = lease
                b = lease.browser_proxy_settings()
                a = holder["a_settings"]
                assert b["server"] != a["server"]
                assert b["username"] != a["username"] and b["password"] != a["password"]
                with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                    holder["a"].browser_proxy_settings()
                with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                    await holder["a"].close()
                # Credential pair from another lease cannot authorize this listener.
                wrong = {**b, "username": a["username"], "password": a["password"]}
                assert await _connect(wrong, "other.example") == 407
                assert await _connect(b, "allowed.example") == 403
                other_ready.set()

    try:
        await asyncio.wait_for(asyncio.gather(owner_a(), owner_b()), 8)
        assert resolved == ["allowed.example"]
        assert connected == [("8.8.8.8", 443)]
        for name in ("a", "b"):
            with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                holder[name].browser_proxy_settings()
        with pytest.raises(OSError):
            await asyncio.open_connection(*_proxy_address(holder["a_settings"]))
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_scope_exit_closes_retained_lease_and_revokes_credentials() -> None:
    async with task_runtime_scope("retained-task", "user"):
        ctx = task_scoped_connect_proxy(frozenset({"allowed.example"}))
        lease = await ctx.__aenter__()
        settings = lease.browser_proxy_settings()
    try:
        with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
            lease.browser_proxy_settings()
        with pytest.raises(OSError):
            await asyncio.open_connection(*_proxy_address(settings))
    finally:
        await ctx.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_exception_and_cancellation_close_listener() -> None:
    async with task_runtime_scope("exception-task", "user"):
        with pytest.raises(ValueError, match="fixture-error"):
            async with task_scoped_connect_proxy(frozenset({"allowed.example"})) as lease:
                address = _proxy_address(lease.browser_proxy_settings())
                raise ValueError("fixture-error")
        with pytest.raises(OSError):
            await asyncio.open_connection(*address)

    opened = asyncio.Event()
    holder = {}

    async def waiting_task():
        async with task_runtime_scope("cancel-task", "user"):
            async with task_scoped_connect_proxy(frozenset({"allowed.example"})) as lease:
                holder["settings"] = lease.browser_proxy_settings()
                opened.set()
                await asyncio.Future()

    task = asyncio.create_task(waiting_task())
    await opened.wait()
    address = _proxy_address(holder["settings"])
    reader, writer = await asyncio.open_connection(*address)
    try:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, 1)
        assert await asyncio.wait_for(reader.read(), 1) == b""
        with pytest.raises(OSError):
            await asyncio.open_connection(*address)
    finally:
        writer.close()
        await writer.wait_closed()


@pytest.mark.asyncio
async def test_scope_exit_while_listener_starting_does_not_leak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    starting = asyncio.Event()
    proceed = asyncio.Event()
    observed = {}
    original_start = LoopbackConnectProxy.start

    async def delayed_start(proxy: LoopbackConnectProxy):
        starting.set()
        await proceed.wait()
        address = await original_start(proxy)
        observed["address"] = address
        return address

    monkeypatch.setattr(LoopbackConnectProxy, "start", delayed_start)

    async def late_child():
        with pytest.raises(RuntimeError, match="task_proxy_scope_required"):
            async with task_scoped_connect_proxy(frozenset({"allowed.example"})):
                pytest.fail("closed scope opened proxy")

    async def release_start(scope):
        while not scope.closed:
            await asyncio.sleep(0)
        proceed.set()

    async with task_runtime_scope("starting-task", "user") as scope:
        child = asyncio.create_task(late_child())
        await starting.wait()
        release = asyncio.create_task(release_start(scope))
    await asyncio.wait_for(child, 2)
    await asyncio.wait_for(release, 2)
    with pytest.raises(OSError):
        await asyncio.open_connection(*observed["address"])
