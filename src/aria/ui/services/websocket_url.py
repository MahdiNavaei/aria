"""Loopback-only plaintext WebSocket endpoints for legacy local UI clients."""

from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def validate_websocket_url(value: str) -> str:
    """Reject credentials, fragments, and remote plaintext transport."""
    parsed = urlsplit(value)
    if parsed.scheme not in {"ws", "wss"} or not parsed.hostname:
        msg = "Invalid WebSocket endpoint."
        raise ValueError(msg)
    if parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        msg = "WebSocket endpoint must not contain credentials, query, or fragment."
        raise ValueError(msg)
    if parsed.scheme == "ws" and parsed.hostname.lower() not in _LOOPBACK_HOSTS:
        msg = "Remote ARIA WebSocket endpoints require TLS (wss)."
        raise ValueError(msg)
    return value


def websocket_base_url(host: str, port: int) -> str:
    """Convert a bind address into a safe connect address."""
    normalized = str(host).strip().lower().strip("[]")
    if normalized in {"0.0.0.0", "::", ""}:
        normalized = "127.0.0.1"
    if any(char in normalized for char in "/@?#"):
        msg = "Invalid API host."
        raise ValueError(msg)
    scheme = "ws" if normalized in _LOOPBACK_HOSTS else "wss"
    authority = f"[{normalized}]:{port}" if ":" in normalized else f"{normalized}:{port}"
    return validate_websocket_url(urlunsplit((scheme, authority, "/ws", "", "")))
