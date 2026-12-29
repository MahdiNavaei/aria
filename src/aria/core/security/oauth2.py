"""OAuth2 provider registry and authorization URL helpers."""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from urllib.parse import urlencode


@dataclass(slots=True)
class OAuth2Provider:
    """One OAuth2 provider configuration."""

    name: str
    client_id: str
    auth_url: str
    token_url: str
    scopes: list[str] = field(default_factory=list)

    def build_authorize_url(self, redirect_uri: str, state: str) -> str:
        """Construct provider authorization URL."""
        query = urlencode(
            {
                "client_id": self.client_id,
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": " ".join(self.scopes),
                "state": state,
            },
        )
        return f"{self.auth_url}?{query}"


class OAuth2Registry:
    """Registry for configured OAuth2 providers."""

    def __init__(self) -> None:
        self._providers: dict[str, OAuth2Provider] = {}
        self._state_cache: set[str] = set()

    def register(self, provider: OAuth2Provider) -> None:
        """Register or replace provider."""
        self._providers[provider.name] = provider

    def get(self, provider_name: str) -> OAuth2Provider | None:
        """Get provider by name."""
        return self._providers.get(provider_name)

    def list_names(self) -> list[str]:
        """List registered provider names."""
        return sorted(self._providers.keys())

    def issue_state(self) -> str:
        """Create anti-CSRF state token."""
        token = secrets.token_urlsafe(24)
        self._state_cache.add(token)
        return token

    def consume_state(self, token: str) -> bool:
        """Validate and consume state token."""
        if token not in self._state_cache:
            return False
        self._state_cache.remove(token)
        return True


_registry: OAuth2Registry | None = None


def get_oauth2_registry() -> OAuth2Registry:
    """Return singleton OAuth2 registry."""
    global _registry  # noqa: PLW0603
    if _registry is None:
        _registry = OAuth2Registry()
    return _registry
