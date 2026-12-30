"""Loopback-only, authenticated HTTPS CONNECT proxy prototype.

The proxy is intentionally not integrated into ARIA browser execution. It
requires an explicit host-authorization callback and routes connections only
to numeric endpoints validated by resolved_destination.
"""

from __future__ import annotations

import asyncio
import base64
import hmac
import inspect
import ipaddress
import math
import re
import secrets
import socket
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from aria.core.hand.guards.resolved_destination import (
    DestinationResolutionError,
    NumericEndpoint,
    ResolvedDestination,
    resolve_destination,
)
from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer

_Authorizer = Callable[[str], bool | Awaitable[bool]]
_Resolver = Callable[..., Awaitable[Any]]
_Connector = Callable[
    [NumericEndpoint],
    Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]],
]

_MAX_HEADER_BYTES = 8192
_MAX_HEADER_LINES = 64
_MAX_AUTHORITY_BYTES = 512
_COPY_CHUNK_BYTES = 64 * 1024
_HEADER_NAME = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_DNS_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def _validate_positive_timeout(value: float, name: str) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"invalid_{name}_timeout")


_STATUS_TEXT = {
    200: "Connection Established",
    400: "Bad Request",
    403: "Forbidden",
    405: "Method Not Allowed",
    407: "Proxy Authentication Required",
    408: "Request Timeout",
    431: "Request Header Fields Too Large",
    502: "Bad Gateway",
    503: "Service Unavailable",
}


class _RequestRejected(Exception):
    def __init__(self, status: int) -> None:
        super().__init__()
        self.status = status


class LoopbackConnectProxy:
    """Small per-task proxy for explicitly authorized HTTPS CONNECT tunnels.

    Authorization must return exactly True to allow access. Synchronous policy
    callbacks must be nonblocking; use an async callback for bounded I/O.
    Bearer remains the default for controlled clients. Basic is opt-in for
    native proxy clients; credentials are ephemeral and must not be logged.
    """

    def __init__(
        self,
        *,
        authorize_host: _Authorizer | None = None,
        auth_mode: Literal["bearer", "basic"] = "bearer",
        resolver: _Resolver | None = None,
        connector: _Connector | None = None,
        header_timeout: float = 2.0,
        authorization_timeout: float = 1.0,
        resolution_timeout: float = 2.0,
        connect_timeout: float = 3.0,
        idle_timeout: float = 15.0,
        max_connection_duration: float = 120.0,
        max_connections: int = 16,
    ) -> None:
        if auth_mode not in ("bearer", "basic"):
            raise ValueError("unsupported_proxy_auth_mode")
        for name, value in (
            ("header", header_timeout),
            ("authorization", authorization_timeout),
            ("resolution", resolution_timeout),
            ("connection", connect_timeout),
            ("idle", idle_timeout),
            ("maximum_duration", max_connection_duration),
        ):
            _validate_positive_timeout(value, name)
        if (
            isinstance(max_connections, bool)
            or not isinstance(max_connections, int)
            or max_connections < 1
        ):
            raise ValueError("invalid_max_connections")
        self._authorize_host = authorize_host
        self._resolver = resolver
        self._connector = connector
        self._header_timeout = float(header_timeout)
        self._authorization_timeout = float(authorization_timeout)
        self._resolution_timeout = float(resolution_timeout)
        self._connect_timeout = float(connect_timeout)
        self._idle_timeout = float(idle_timeout)
        self._max_connection_duration = float(max_connection_duration)
        self._max_connections = max_connections
        self._auth_mode = auth_mode
        self._auth_token = secrets.token_urlsafe(32)
        self._basic_credentials: tuple[str, str] | None = None
        if auth_mode == "basic":
            username = secrets.token_urlsafe(18)
            password = secrets.token_urlsafe(32)
            self._basic_credentials = (username, password)
            encoded = base64.b64encode(f"{username}:{password}".encode("ascii")).decode("ascii")
            self._expected_authorization = f"Basic {encoded}"
        else:
            self._expected_authorization = f"Bearer {self._auth_token}"
        self._server: asyncio.AbstractServer | None = None
        self._stopping = False
        self._active_connections = 0
        self._tasks: set[asyncio.Task[Any]] = set()
        self._writers: set[asyncio.StreamWriter] = set()

    @property
    def auth_token(self) -> str:
        """Return this instance's ephemeral token for local client configuration."""
        return self._auth_token

    @property
    def basic_credentials(self) -> tuple[str, str]:
        """Return this instance's Basic username and password for local client setup."""
        if self._basic_credentials is None:
            raise RuntimeError("basic_proxy_auth_not_enabled")
        return self._basic_credentials

    @property
    def listen_address(self) -> tuple[str, int]:
        """Return the loopback address after start()."""
        if self._server is None or not self._server.sockets:
            raise RuntimeError("proxy_not_started")
        host, port = self._server.sockets[0].getsockname()[:2]
        return str(host), int(port)

    @property
    def is_running(self) -> bool:
        return self._server is not None and self._server.is_serving()

    @property
    def active_connections(self) -> int:
        return self._active_connections

    @property
    def handler_count(self) -> int:
        return len(self._tasks)

    async def start(self) -> tuple[str, int]:
        """Start the listener on IPv4 loopback only."""
        if self._server is not None:
            return self.listen_address
        self._stopping = False
        self._server = await asyncio.start_server(
            self._handle_client,
            host="127.0.0.1",
            port=0,
            limit=_MAX_HEADER_BYTES,
            backlog=self._max_connections,
        )
        host, _port = self.listen_address
        if not ipaddress.ip_address(host).is_loopback:
            await self.stop()
            raise RuntimeError("proxy_loopback_bind_failed")
        return self.listen_address

    async def stop(self) -> None:
        """Close the listener and cancel/clean every active tunnel task."""
        self._stopping = True
        server, self._server = self._server, None
        if server is not None:
            server.close()
        current = asyncio.current_task()
        tasks = [task for task in self._tasks if task is not current and not task.done()]
        for writer in tuple(self._writers):
            writer.close()
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        # On Python 3.12+, wait_closed can wait for active connections.
        # Revoke/cancel them before awaiting listener closure.
        if server is not None:
            await server.wait_closed()
        self._writers.clear()

    async def __aenter__(self) -> LoopbackConnectProxy:
        await self.start()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.stop()

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
    ) -> None:
        task = asyncio.current_task()
        if task is not None:
            self._tasks.add(task)
        self._writers.add(client_writer)
        counted = False
        upstream_writer: asyncio.StreamWriter | None = None
        tunnel_started = False
        deadline = asyncio.get_running_loop().time() + self._max_connection_duration
        try:
            if self._stopping:
                return
            if self._active_connections >= self._max_connections:
                await self._write_status(client_writer, 503, deadline)
                return
            self._active_connections += 1
            counted = True

            remaining = self._remaining(deadline)
            if remaining <= 0:
                await self._write_status(client_writer, 408, deadline)
                return
            try:
                request_bytes = await asyncio.wait_for(
                    reader.readuntil(b"\r\n\r\n"),
                    timeout=min(self._header_timeout, remaining),
                )
            except asyncio.LimitOverrunError:
                await self._write_status(client_writer, 431, deadline)
                return
            except TimeoutError:
                await self._write_status(client_writer, 408, deadline)
                return
            except asyncio.IncompleteReadError:
                return
            try:
                hostname, authorization = self._parse_connect_request(request_bytes)
            except _RequestRejected as exc:
                await self._write_status(client_writer, exc.status, deadline)
                return

            if authorization is None or not hmac.compare_digest(
                authorization, self._expected_authorization
            ):
                await self._write_status(client_writer, 407, deadline)
                return
            if not await self._is_authorized(hostname, deadline):
                await self._write_status(client_writer, 403, deadline)
                return

            remaining = self._remaining(deadline)
            if remaining <= 0:
                await self._write_status(client_writer, 408, deadline)
                return
            authority = f"[{hostname}]:443" if ":" in hostname else f"{hostname}:443"
            try:
                destination = await resolve_destination(
                    f"https://{authority}/",
                    resolver=self._resolver,
                    timeout=min(self._resolution_timeout, remaining),
                )
            except asyncio.CancelledError:
                raise
            except (DestinationResolutionError, TimeoutError, OSError):
                await self._write_status(client_writer, 403, deadline)
                return
            except Exception:  # noqa: BLE001
                await self._write_status(client_writer, 403, deadline)
                return

            try:
                upstream_reader, upstream_writer = await self._connect_numeric(
                    destination,
                    deadline,
                )
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                await self._write_status(client_writer, 502, deadline)
                return
            self._writers.add(upstream_writer)
            await self._write_success(client_writer, deadline)
            tunnel_started = True
            await self._tunnel(reader, client_writer, upstream_reader, upstream_writer, deadline)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            if not tunnel_started:
                await self._write_status(client_writer, 502, deadline)
        finally:
            for writer in (upstream_writer, client_writer):
                if writer is not None:
                    self._writers.discard(writer)
                    writer.close()
                    try:
                        await asyncio.wait_for(writer.wait_closed(), timeout=0.25)
                    except (TimeoutError, OSError, asyncio.CancelledError):
                        pass
            if counted:
                self._active_connections -= 1
            if task is not None:
                self._tasks.discard(task)

    @staticmethod
    def _parse_connect_request(raw: bytes) -> tuple[str, str | None]:
        if len(raw) > _MAX_HEADER_BYTES or not raw.endswith(b"\r\n\r\n"):
            raise _RequestRejected(431 if len(raw) > _MAX_HEADER_BYTES else 400)
        if any((byte < 0x20 and byte not in {0x0A, 0x0D}) or byte == 0x7F for byte in raw):
            raise _RequestRejected(400)
        lines = raw[:-4].split(b"\r\n")
        if not lines or len(lines) > _MAX_HEADER_LINES + 1:
            raise _RequestRejected(431)
        if any(b"\r" in line or b"\n" in line for line in lines):
            raise _RequestRejected(400)
        try:
            request_line = lines[0].decode("ascii")
            parts = request_line.split(" ")
            if len(parts) != 3 or any(not part for part in parts):
                raise _RequestRejected(400)
            method, target, version = parts
        except UnicodeDecodeError as exc:
            raise _RequestRejected(400) from exc
        if method != "CONNECT":
            raise _RequestRejected(405)
        if version != "HTTP/1.1":
            raise _RequestRejected(400)
        if len(target.encode("ascii")) > _MAX_AUTHORITY_BYTES:
            raise _RequestRejected(400)

        headers: dict[str, str] = {}
        for line in lines[1:]:
            if not line or b":" not in line:
                raise _RequestRejected(400)
            name_bytes, value_bytes = line.split(b":", 1)
            try:
                name = name_bytes.decode("ascii")
                value = value_bytes.decode("ascii").strip(" ")
            except UnicodeDecodeError as exc:
                raise _RequestRejected(400) from exc
            if not _HEADER_NAME.fullmatch(name):
                raise _RequestRejected(400)
            key = name.lower()
            if key in headers:
                raise _RequestRejected(400)
            headers[key] = value
        if "content-length" in headers or "transfer-encoding" in headers:
            raise _RequestRejected(400)
        host_header = headers.get("host")
        if host_header is None:
            raise _RequestRejected(400)
        try:
            target_host = _parse_connect_authority(target)
            header_host = _parse_connect_authority(host_header)
        except ValueError as exc:
            raise _RequestRejected(400) from exc
        if header_host != target_host:
            raise _RequestRejected(400)
        return target_host, headers.get("proxy-authorization")

    async def _is_authorized(self, hostname: str, deadline: float) -> bool:
        if self._authorize_host is None:
            return False
        remaining = min(self._authorization_timeout, self._remaining(deadline))
        if remaining <= 0:
            return False
        try:
            result = self._authorize_host(hostname)
            if inspect.isawaitable(result):
                result = await asyncio.wait_for(result, timeout=remaining)
            return result is True
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            return False

    async def _connect_numeric(
        self,
        destination: ResolvedDestination,
        deadline: float,
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        timeout = min(self._connect_timeout, self._remaining(deadline))
        if timeout <= 0:
            raise TimeoutError
        connect_deadline = asyncio.get_running_loop().time() + timeout
        failures: list[Exception] = []
        for endpoint in destination.endpoints:
            remaining = connect_deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                break
            try:
                operation = (
                    self._connector(endpoint)
                    if self._connector is not None
                    else _open_numeric_tcp(endpoint)
                )
                return await asyncio.wait_for(operation, timeout=remaining)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                failures.append(exc)
        if failures:
            raise ConnectionError("numeric_endpoint_unavailable") from failures[-1]
        raise TimeoutError("numeric_connect_deadline_elapsed")

    async def _tunnel(
        self,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
        upstream_reader: asyncio.StreamReader,
        upstream_writer: asyncio.StreamWriter,
        deadline: float,
    ) -> None:
        remaining = self._remaining(deadline)
        if remaining <= 0:
            return
        tasks = (
            asyncio.create_task(self._copy(client_reader, upstream_writer)),
            asyncio.create_task(self._copy(upstream_reader, client_writer)),
        )
        try:
            await asyncio.wait_for(asyncio.gather(*tasks), timeout=remaining)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _copy(
        self,
        source: asyncio.StreamReader,
        destination: asyncio.StreamWriter,
    ) -> None:
        while True:
            data = await asyncio.wait_for(
                source.read(_COPY_CHUNK_BYTES),
                timeout=self._idle_timeout,
            )
            if not data:
                if destination.can_write_eof():
                    destination.write_eof()
                    await asyncio.wait_for(destination.drain(), timeout=self._idle_timeout)
                return
            destination.write(data)
            await asyncio.wait_for(destination.drain(), timeout=self._idle_timeout)

    async def _write_status(
        self,
        writer: asyncio.StreamWriter,
        status: int,
        deadline: float,
    ) -> None:
        text = _STATUS_TEXT.get(status, "Bad Request")
        challenge = (
            'Proxy-Authenticate: Basic realm="ARIA scoped CONNECT"\r\n'
            if status == 407 and self._auth_mode == "basic"
            else ""
        )
        response = (
            f"HTTP/1.1 {status} {text}\r\n"
            f"{challenge}"
            "Content-Length: 0\r\n"
            "Connection: close\r\n\r\n"
        ).encode("ascii")
        try:
            writer.write(response)
            await asyncio.wait_for(
                writer.drain(),
                timeout=max(0.01, min(self._header_timeout, self._remaining(deadline))),
            )
        except Exception:  # noqa: BLE001
            pass

    async def _write_success(self, writer: asyncio.StreamWriter, deadline: float) -> None:
        writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await asyncio.wait_for(
            writer.drain(),
            timeout=max(0.01, min(self._header_timeout, self._remaining(deadline))),
        )

    @staticmethod
    def _remaining(deadline: float) -> float:
        return deadline - asyncio.get_running_loop().time()


def _parse_connect_authority(authority: str) -> str:
    if (
        not authority
        or len(authority) > _MAX_AUTHORITY_BYTES
        or any(char.isspace() or ord(char) < 0x21 or ord(char) > 0x7E for char in authority)
        or "@" in authority
        or "%" in authority
        or "\\" in authority
    ):
        raise ValueError("invalid_connect_authority")
    if authority.startswith("["):
        close = authority.find("]")
        if close < 0 or authority[close + 1 :] != ":443":
            raise ValueError("invalid_connect_authority")
        literal = authority[1:close]
        try:
            address = ipaddress.IPv6Address(literal)
        except ValueError as exc:
            raise ValueError("invalid_connect_authority") from exc
        if address.scope_id is not None:
            raise ValueError("invalid_connect_authority")
        return address.compressed.lower()
    if authority.count(":") != 1:
        raise ValueError("invalid_connect_authority")
    raw_host, raw_port = authority.rsplit(":", 1)
    if raw_port != "443" or not raw_host or any(char in raw_host for char in "/?#[]"):
        raise ValueError("invalid_connect_authority")
    canonical = UrlCanonicalizer.canonicalize(f"https://{raw_host}/")
    hostname = canonical.host_normalized
    if not hostname or ":" in hostname:
        raise ValueError("invalid_connect_authority")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        if len(hostname) > 253 or any(
            not _DNS_LABEL.fullmatch(label) for label in hostname.split(".")
        ):
            raise ValueError("invalid_connect_authority")
    return hostname


async def _open_numeric_tcp(
    endpoint: NumericEndpoint,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Connect raw TCP to a validated numeric sockaddr without DNS or TLS."""
    sock = socket.socket(endpoint.family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
    try:
        sock.setblocking(False)
        await asyncio.get_running_loop().sock_connect(sock, endpoint.sockaddr)
        return await asyncio.open_connection(sock=sock)
    except BaseException:  # noqa: BLE001
        sock.close()
        raise
