"""Agent roles and base permissions."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    OBSERVER = "observer"
    ASSISTANT = "assistant"
    EXECUTOR = "executor"
    ADMIN = "admin"


class ResourceCategory(str, Enum):
    USER_DATA = "user_data"
    JOB_LISTINGS = "job_listings"
    APPLICATIONS = "applications"
    DOCUMENTS = "documents"
    CREDENTIALS = "credentials"
    SYSTEM = "system"
    EXTERNAL_API = "external_api"


class ActionType(str, Enum):
    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    SUBMIT = "submit"


class RolePermissions(BaseModel):
    """Base permissions for a role (further restricted by context + trust)."""

    role: AgentRole
    allowed: list[str] = Field(default_factory=list)
    denied: list[str] = Field(default_factory=list)
    max_actions_per_minute: int = 60
    max_data_access_mb: int = 100
    require_confirmation_for: list[str] = Field(default_factory=list)

    def can_perform(self, resource: str, action: str) -> bool:
        perm = f"{resource}.{action}"
        for d in self.denied:
            if d == perm:
                return False
            if d.endswith(".*") and perm.startswith(d[:-2]):
                return False
            if d.startswith("*.") and perm.endswith(d[1:]):
                return False
        for a in self.allowed:
            if a == perm or a == "*.*":
                return True
            if a.endswith(".*") and perm.startswith(a[:-2]):
                return True
            if a.startswith("*.") and perm.endswith(a[1:]):
                return True
        return False


# ---------------------------------------------------------------------------
# Pre-defined role definitions
# ---------------------------------------------------------------------------

OBSERVER_PERMISSIONS = RolePermissions(
    role=AgentRole.OBSERVER,
    allowed=["user_data.read", "job_listings.read", "applications.read", "documents.read"],
    denied=["credentials.*", "*.delete", "*.submit"],
    max_actions_per_minute=100,
)

ASSISTANT_PERMISSIONS = RolePermissions(
    role=AgentRole.ASSISTANT,
    allowed=[
        "user_data.read", "job_listings.*", "applications.read",
        "applications.create", "applications.update", "documents.*",
    ],
    denied=["credentials.*", "*.delete", "applications.submit"],
    require_confirmation_for=["applications.create", "documents.create"],
    max_actions_per_minute=60,
)

EXECUTOR_PERMISSIONS = RolePermissions(
    role=AgentRole.EXECUTOR,
    allowed=["user_data.read", "job_listings.*", "applications.*", "documents.*"],
    denied=["credentials.delete", "system.delete"],
    require_confirmation_for=["applications.submit"],
    max_actions_per_minute=30,
)

ADMIN_PERMISSIONS = RolePermissions(
    role=AgentRole.ADMIN,
    allowed=["*.*"],
    denied=[],
    require_confirmation_for=["*.delete", "credentials.*"],
    max_actions_per_minute=20,
)

ROLE_DEFINITIONS: dict[AgentRole, RolePermissions] = {
    AgentRole.OBSERVER: OBSERVER_PERMISSIONS,
    AgentRole.ASSISTANT: ASSISTANT_PERMISSIONS,
    AgentRole.EXECUTOR: EXECUTOR_PERMISSIONS,
    AgentRole.ADMIN: ADMIN_PERMISSIONS,
}


def get_role_permissions(role: AgentRole) -> RolePermissions:
    return ROLE_DEFINITIONS.get(role, OBSERVER_PERMISSIONS)
