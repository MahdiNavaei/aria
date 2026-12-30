"""Actual Chromium CONNECT integration against a synthetic loopback TLS fixture."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import socket
import ssl
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from playwright.async_api import Error, async_playwright

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, ExecutionContext
from aria.core.hand.guards.scoped_proxy_lease import task_scoped_connect_proxy
from aria.core.task_scope import task_runtime_scope


def _tls_fixture(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fixture.example")])
    now = datetime.now(UTC)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("fixture.example")]), critical=False)
            .sign(key, hashes.SHA256()))
    cert_path = tmp_path / "fixture-cert.pem"
    key_path = tmp_path / "fixture-key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,
                          serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert_path, key_path)
    public = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return ctx, base64.b64encode(hashlib.sha256(public).digest()).decode("ascii")


@pytest.mark.e2e
async def test_real_browser_lease_authorizes_connect_and_never_falls_back(skip_if_not_e2e, tmp_path):
    tls, pin = _tls_fixture(tmp_path)
    resolved: list[str] = []
    connected = []
    requests: list[bytes] = []
    async def upstream(reader, writer):
        try:
            request = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 3)
            requests.append(request)
            body = b"<html><body>leased synthetic fixture</body></html>"
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n"
                         + f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
            await writer.drain()
        except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass
    server = await asyncio.start_server(upstream, "127.0.0.1", 0, ssl=tls)
    port = server.sockets[0].getsockname()[1]
    async def resolver(hostname, requested_port):
        resolved.append(hostname)
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("8.8.8.8", requested_port))]
    async def connector(endpoint):
        connected.append(endpoint.sockaddr)
        # Controlled fixture only: never connect to the public address.
        return await asyncio.open_connection("127.0.0.1", port)
    try:
        async with task_runtime_scope("lease-browser", "alice"):
            async with async_playwright() as real_pw:
                adapter = None
                async with task_scoped_connect_proxy(
                    frozenset({"fixture.example"}), resolver=resolver, connector=connector,
                ) as lease:
                    adapter = BrowserAdapter(proxy_lease=lease)
                    class FixtureChromium:
                        async def launch(self, **kwargs):
                            # Trust only the generated fixture key, not arbitrary
                            # certificates. Production adapter passes no override.
                            kwargs["args"] = [*kwargs["args"], f"--ignore-certificate-errors-spki-list={pin}"]
                            if os.getenv("ARIA_TEST_CHROMIUM_EXECUTABLE"):
                                kwargs["executable_path"] = os.environ["ARIA_TEST_CHROMIUM_EXECUTABLE"]
                            return await real_pw.chromium.launch(**kwargs)
                    adapter._playwright = SimpleNamespace(chromium=FixtureChromium())
                    adapter._browser = await adapter._launch_browser_with_fallback(headless=True, slow_mo=0)
                    adapter._context = await adapter._new_context(viewport={"width": 800, "height": 600})
                    page = await adapter._context.new_page()
                    adapter._page = page
                    await page.goto("https://fixture.example/", timeout=8000)
                    assert "leased synthetic fixture" in await page.locator("body").inner_text()
                    assert any(b"GET / HTTP" in request and b"Host: fixture.example" in request for request in requests)
                    assert resolved and set(resolved) == {"fixture.example"}
                    assert connected and set(connected) == {("8.8.8.8", 443)}
                    for denied in ("https://denied.example/", "http://fixture.example/", "https://fixture.example:444/"):
                        with pytest.raises(Error):
                            await page.goto(denied, timeout=3000)
                    assert set(resolved) == {"fixture.example"}
                    assert set(connected) == {("8.8.8.8", 443)}
                    with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                        await adapter._launch_browser_with_fallback(headless=True, slow_mo=0, prefer_system=True)
                assert adapter is not None
                assert adapter.page is None and await adapter.get_current_url() is None
                counts = (len(resolved), len(connected), len(requests))
                # A retained raw page cannot continue using the closed tunnel.
                with pytest.raises(Error):
                    await page.goto("https://fixture.example/after-revoke", timeout=3000)
                assert (len(resolved), len(connected), len(requests)) == counts
                with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                    await adapter._new_context(viewport={"width": 800, "height": 600})
                with pytest.raises(RuntimeError, match="task_proxy_lease_unavailable"):
                    await adapter._launch_browser_with_fallback(headless=True, slow_mo=0)
                blocked = await adapter.execute(Capability.WEB_EXTRACT, {}, ExecutionContext(session_id="lease-browser"))
                assert not blocked.success
                await adapter._context.close()
                await adapter._browser.close()
    finally:
        server.close()
        await server.wait_closed()
