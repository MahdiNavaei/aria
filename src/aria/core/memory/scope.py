"""Versioned memory keys for tenant/user/run isolation."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote


def _identity(value: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("invalid_memory_identity")
    if len(value.encode("utf-8")) > 256 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError("invalid_memory_identity")
    return value


def _encode(value: str) -> str:
    # Delimiters, percent signs, Unicode and punctuation are encoded losslessly.
    return quote(_identity(value), safe="-_.~")


@dataclass(frozen=True, slots=True)
class MemoryScope:
    """Stable scope fields used in memory keys; v1 is never read implicitly."""

    tenant_id: str
    user_id: str
    run_id: str
    agent_id: str = "brain"
    version: int = 2

    def __post_init__(self) -> None:
        for value in (self.tenant_id, self.user_id, self.run_id, self.agent_id):
            _identity(value)
        if self.version != 2:
            raise ValueError("unsupported_memory_scope_version")

    @classmethod
    def create(
        cls,
        *,
        tenant_id: str,
        user_id: str,
        run_id: str,
        agent_id: str = "brain",
    ) -> MemoryScope:
        return cls(tenant_id=tenant_id, user_id=user_id, run_id=run_id, agent_id=agent_id)

    def scoped_session_id(self, namespace: str = "working") -> str:
        return (
            f"v{self.version}:tenant:{_encode(self.tenant_id)}:user:{_encode(self.user_id)}:"
            f"run:{_encode(self.run_id)}:agent:{_encode(self.agent_id)}:{_encode(namespace)}"
        )

    def scoped_user_id(self, namespace: str) -> str:
        return f"v{self.version}:tenant:{_encode(self.tenant_id)}:user:{_encode(self.user_id)}:{_encode(namespace)}"

    def metadata(self) -> dict[str, str]:
        return {
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "run_id": self.run_id,
            "agent_id": self.agent_id,
            "scope_version": str(self.version),
        }
