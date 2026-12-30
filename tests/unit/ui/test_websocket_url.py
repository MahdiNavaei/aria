import pytest

from aria.ui.services.websocket_url import validate_websocket_url, websocket_base_url


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "0.0.0.0", "::", "::1"])
def test_loopback_and_wildcard_bind_addresses_are_local(host):
    url = websocket_base_url(host, 8000)
    assert url.startswith("ws:")
    assert "0.0.0.0" not in url
    assert validate_websocket_url(url) == url


def test_remote_defaults_to_secure_transport():
    assert websocket_base_url("remote.example", 443) == "wss://remote.example:443/ws"


@pytest.mark.parametrize("url", [
    "ws://remote.example/ws",
    "ws://192.168.1.3/ws",
    "wss://user:pass@remote.example/ws",
    "wss://remote.example/ws?token=abc",
    "https://remote.example/ws",
])
def test_unsafe_endpoints_fail_closed(url):
    with pytest.raises(ValueError):
        validate_websocket_url(url)
