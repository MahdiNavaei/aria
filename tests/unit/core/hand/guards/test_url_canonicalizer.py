from __future__ import annotations

import pytest

from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer


@pytest.mark.parametrize(
    ("url", "expected_host", "expected_ip"),
    [
        ("http://0x7f000001/", "127.0.0.1", "127.0.0.1"),
        ("http://2130706433/", "127.0.0.1", "127.0.0.1"),
        ("http://[::1]/", "::1", "::1"),
    ],
)
def test_url_canonicalizer_normalizes_legacy_and_ipv6_hosts(
    url: str,
    expected_host: str,
    expected_ip: str,
) -> None:
    canonical = UrlCanonicalizer.canonicalize(url)
    assert canonical.host_normalized == expected_host
    assert canonical.ip == expected_ip


def test_url_canonicalizer_strips_userinfo_from_host() -> None:
    canonical = UrlCanonicalizer.canonicalize("http://user:pass@evil.com/path")
    assert canonical.host_normalized == "evil.com"
    assert "user:pass@" not in canonical.canonical_url


def test_url_canonicalizer_normalizes_idn_to_ascii() -> None:
    canonical = UrlCanonicalizer.canonicalize("https://bücher.de")
    assert canonical.host_ascii == "xn--bcher-kva.de"
    assert canonical.host_normalized == "xn--bcher-kva.de"


def test_url_canonicalizer_handles_about_blank_without_crashing() -> None:
    canonical = UrlCanonicalizer.canonicalize("about:blank")
    assert canonical.scheme == "about"
    assert canonical.host_normalized == ""
    assert canonical.port is None
    assert canonical.canonical_url == "about:blank"

