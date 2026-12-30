"""Opt-in CONNECT proxy lease owned by a live task runtime scope.

This binds credential retrieval and listener lifetime to the task's Python
scope. An explicitly constructed leased BrowserAdapter can opt in; this is
not an OS/network sandbox. A party that
obtains the credentials could use them while the lease is open; callers must
keep them private and configure an independent network boundary in production.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

from aria.core.hand.guards.loopback_connect_proxy import LoopbackConnectProxy
from aria.core.hand.guards.resolved_destination import NumericEndpoint
from aria.core.hand.guards.ssrf_guard import SSRFGuard
from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer
from aria.core.task_scope import (
    PROXY_LEASE_SERVICE,
    TaskRuntimeScope,
    active_task_scope,
    current_task_scope,
)

_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def _validate_hosts(hosts: frozenset[str]) -> frozenset[str]:
    """Require exact canonical hostnames; the resolver verifies public addresses."""
    if not isinstance(hosts, frozenset) or not hosts:
        raise ValueError("explicit_proxy_host_allowlist_required")
    for host in hosts:
        if (
            not isinstance(host, str)
            or not host.isascii()
            or len(host) > 253
            or "." not in host
            or any(not _DNS_LABEL.fullmatch(label) for label in host.split("."))
        ):
            raise ValueError("invalid_proxy_host_allowlist_entry")
        url = f"https://{host}/"
        canonical = UrlCanonicalizer.canonicalize(url)
        if (
            canonical.ip is not None
            or canonical.host_normalized != host
            or not SSRFGuard.evaluate(url).allowed
        ):
            raise ValueError("invalid_proxy_host_allowlist_entry")
    return hosts


class TaskScopedProxyLease:
    """A per-scope proxy lease; use only through ``task_scoped_connect_proxy``."""

    def __init__(
        self,
        scope: TaskRuntimeScope,
        allowed_hosts: frozenset[str],
        *,
        resolver: Callable[..., Awaitable[Any]] | None = None,
        connector: Callable[
            [NumericEndpoint], Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]
        ]
        | None = None,
    ) -> None:
        self._scope = scope
        self._session_id = scope.session_id
        self._user_id = scope.user_id
        self._allowed_hosts = _validate_hosts(allowed_hosts)
        self._uses_injected_test_transport = resolver is not None and connector is not None
        self._open = False
        self._closing = False
        self._lifecycle_lock = asyncio.Lock()
        self._stop_task: asyncio.Task[None] | None = None
        self._proxy = LoopbackConnectProxy(
            auth_mode="basic",
            authorize_host=self._authorize_host,
            resolver=resolver,
            connector=connector,
        )

    def _owns_current_scope(self) -> bool:
        scope = self._scope
        return (
            not scope.closed
            and scope.session_id == self._session_id
            and scope.user_id == self._user_id
            and current_task_scope() is scope
            and active_task_scope(self._session_id) is scope
            and scope.services.get(PROXY_LEASE_SERVICE) is self
        )

    def _live(self) -> bool:
        scope = self._scope
        return bool(self._open and not scope.closed and self._proxy.is_running
                    and scope.session_id == self._session_id and scope.user_id == self._user_id
                    and active_task_scope(self._session_id) is scope
                    and scope.services.get(PROXY_LEASE_SERVICE) is self)

    def usable_by_owner(self) -> bool:
        return self._live() and self._owns_current_scope()

    def is_injected_test_transport(self) -> bool:
        """Internal experiment marker; not proof of OS isolation."""
        return self._uses_injected_test_transport and self.usable_by_owner()

    def permits_browser_url(self, url: str) -> bool:
        """Read-only check for the bound browser routing callback.

        Playwright callbacks need not inherit the owner's ContextVar. This
        grants no credential or browser access to the caller.
        """
        try:
            verdict = SSRFGuard.evaluate(url)
            parsed = urlsplit(url)
            return bool(self._live() and verdict.allowed and parsed.scheme == "https"
                        and parsed.port in {None, 443} and verdict.canonical_host in self._allowed_hosts)
        except (ValueError, TypeError):
            return False

    def _authorize_host(self, hostname: str) -> bool:
        return self._open and self._owns_current_scope() and hostname in self._allowed_hosts

    def browser_proxy_settings(self) -> dict[str, str]:
        """Return local Playwright-style proxy settings to the active owning task only."""
        if not self.usable_by_owner():
            raise RuntimeError("task_proxy_lease_unavailable")
        host, port = self._proxy.listen_address
        username, password = self._proxy.basic_credentials
        return {"server": f"http://{host}:{port}", "username": username, "password": password}

    async def _start(self) -> None:
        async with self._lifecycle_lock:
            if self._closing or not self._owns_current_scope():
                raise RuntimeError("task_proxy_scope_required")
            await self._proxy.start()
            if self._closing or not self._owns_current_scope():
                raise RuntimeError("task_proxy_scope_required")
            self._open = True

    async def _stop_listener(self) -> None:
        async with self._lifecycle_lock:
            await self._proxy.stop()

    async def close(self) -> None:
        """Revoke access synchronously, then close listener and tunnel tasks."""
        if current_task_scope() is not self._scope:
            # Idempotent finalization after the owner has already torn down the
            # lease is safe; another live scope may not close our listener.
            if self._stop_task is not None and self._stop_task.done():
                await asyncio.shield(self._stop_task)
                return
            raise RuntimeError("task_proxy_lease_unavailable")
        self._open = False
        self._closing = True
        if self._stop_task is None:
            self._stop_task = asyncio.create_task(self._stop_listener())
        # Single caller cancellation must not cancel listener/tunnel teardown.
        try:
            await asyncio.shield(self._stop_task)
        except asyncio.CancelledError:
            await asyncio.shield(self._stop_task)
            raise


@asynccontextmanager
async def task_scoped_connect_proxy(
    allowed_hosts: frozenset[str],
    *,
    resolver: Callable[..., Awaitable[Any]] | None = None,
    connector: Callable[
        [NumericEndpoint], Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]
    ]
    | None = None,
) -> AsyncIterator[TaskScopedProxyLease]:
    """Open one lease in the exact current scope, using trusted explicit host rules.

    Use a lexical async-with block and an explicitly lease-bound browser.
    Default API tasks do not opt in. The task scope also tears down an
    accidentally retained lease. Injected resolver/connector are test-only.
    """
    scope = current_task_scope()
    if scope is None or scope.closed or active_task_scope(scope.session_id) is not scope:
        raise RuntimeError("task_proxy_scope_required")
    if PROXY_LEASE_SERVICE in scope.services:
        raise RuntimeError("task_proxy_lease_already_active")
    lease = TaskScopedProxyLease(scope, allowed_hosts, resolver=resolver, connector=connector)
    scope.services[PROXY_LEASE_SERVICE] = lease
    try:
        await lease._start()
        yield lease
    finally:
        try:
            await lease.close()
        finally:
            if scope.services.get(PROXY_LEASE_SERVICE) is lease:
                del scope.services[PROXY_LEASE_SERVICE]
