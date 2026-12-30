from __future__ import annotations

import pytest

from aria.core.hand.guards.ssrf_guard import SSRFGuard


@pytest.mark.parametrize(
    ("url", "expected_fragment"),
    [
        ("file:///etc/passwd", "Blocked scheme"),
        ("http://localhost:8000", "Blocked local/metadata host"),
        ("http://127.0.0.1:8080", "Blocked local/metadata host"),
        ("http://[::1]/", "Blocked local/metadata host"),
        ("http://0x7f000001/", "Blocked local/metadata host"),
        ("http://2130706433/", "Blocked local/metadata host"),
        ("http://user:pass@127.0.0.1/admin", "Blocked local/metadata host"),
        ("http://169.254.169.254/latest/meta-data", "Blocked local/metadata host"),
        ("http://10.0.0.10/admin", "Blocked private/internal IP range"),
        ("http://192.168.1.10/dashboard", "Blocked private/internal IP range"),
    ],
)
def test_ssrf_guard_blocks_local_metadata_and_private_ranges(url: str, expected_fragment: str) -> None:
    decision = SSRFGuard.evaluate(url)
    assert decision.allowed is False
    assert expected_fragment in decision.reason


def test_ssrf_guard_allows_public_destination() -> None:
    decision = SSRFGuard.evaluate("https://example.com/path")
    assert decision.allowed is True

@pytest.mark.parametrize("url", [
    "http://127.1/", "http://0177.0.0.1/", "http://0x7f.0.0.1/",
    "http://localhost./", "http://foo.localhost/", "http://10.1/",
    "http://100.64.0.1/", "http://[::ffff:127.0.0.1]/",
    "http://%31%32%37.0.0.1/", "http://public.example:99999/",
    "http://public.example\\@127.0.0.1/", "javascript:alert(1)",
    "http://user:pass@public.example/",
])
def test_ssrf_guard_blocks_browser_ambiguous_destinations(url):
    assert not SSRFGuard.evaluate(url).allowed
