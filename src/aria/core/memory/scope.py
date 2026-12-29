"""Scoped memory keys for tenant/user/run isolation."""

from __future__ import annotations

from dataclasses import dataclass


def _sanitize(value: str) -> str:
    text = str(value or "").strip()
    if not text:
        return "default"
    return "".join(ch if ch.isalnum() or ch in {"-", "_", "."} else "_" for ch in text)


@dataclass(frozen=True, slots=True)
class MemoryScope:
    """Stable scope fields used in memory keys."""

    tenant_id: str
    user_id: str
    run_id: str
    agent_id: str = "brain"
    version: int = 1

    @classmethod
    def create(
        cls,
        *,
        tenant_id: str,
        user_id: str,
        run_id: str,
        agent_id: str = "brain",
    ) -> MemoryScope:
        return cls(
            tenant_id=_sanitize(tenant_id),
            user_id=_sanitize(user_id),
            run_id=_sanitize(run_id),
            agent_id=_sanitize(agent_id),
        )

    def scoped_session_id(self, namespace: str = "working") -> str:
        ns = _sanitize(namespace)
        return (
            f"v{self.version}:tenant:{self.tenant_id}:user:{self.user_id}:"
            f"run:{self.run_id}:agent:{self.agent_id}:{ns}"
        )

    def scoped_user_id(self, namespace: str) -> str:
        ns = _sanitize(namespace)
        return f"v{self.version}:tenant:{self.tenant_id}:user:{self.user_id}:{ns}"

    def metadata(self) -> dict[str, str]:
        return {
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "run_id": self.run_id,
            "agent_id": self.agent_id,
            "scope_version": str(self.version),
        }
