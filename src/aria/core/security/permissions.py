"""Permission tiers, scoped execution checks, and rollback helpers."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from aria.core.schemas.execution import CapabilityCall
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PermissionTier(str):
    """Permission tiers for action execution."""

    READ_ONLY = "READ_ONLY"
    SUGGEST = "SUGGEST"
    EXECUTE_WITH_CONFIRM = "EXECUTE_WITH_CONFIRM"
    AUTONOMOUS = "AUTONOMOUS"


def _normalize_tier(raw: str | None) -> PermissionTier:
    text = str(raw or "").strip().upper()
    if text in {
        PermissionTier.READ_ONLY,
        PermissionTier.SUGGEST,
        PermissionTier.EXECUTE_WITH_CONFIRM,
        PermissionTier.AUTONOMOUS,
    }:
        return PermissionTier(text)
    return PermissionTier.EXECUTE_WITH_CONFIRM


def _normalize_host(raw: str) -> str:
    host = str(raw or "").strip().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _host_from_value(raw: str) -> str:
    value = str(raw or "").strip()
    if not value:
        return ""
    parsed = urlparse(value if "://" in value else f"https://{value}")
    return _normalize_host(parsed.netloc)


def _path_from_value(raw: str) -> Path | None:
    text = str(raw or "").strip()
    if not text:
        return None
    return Path(text).expanduser()


@dataclass(slots=True)
class WebScope:
    """Domain restrictions for web actions."""

    allowed_domains: list[str] = field(default_factory=list)
    deny_domains: list[str] = field(default_factory=list)

    def allows(self, target_domain: str) -> bool:
        domain = _normalize_host(target_domain)
        if not domain:
            return True
        for blocked in self.deny_domains:
            candidate = _normalize_host(blocked)
            if candidate and (domain == candidate or domain.endswith(f".{candidate}")):
                return False
        if not self.allowed_domains:
            return True
        for allowed in self.allowed_domains:
            candidate = _normalize_host(allowed)
            if candidate and (domain == candidate or domain.endswith(f".{candidate}")):
                return True
        return False


@dataclass(slots=True)
class AppScope:
    """Application restrictions for desktop/app actions."""

    allowed_apps: list[str] = field(default_factory=list)
    deny_apps: list[str] = field(default_factory=list)

    def allows(self, app_name: str) -> bool:
        normalized = str(app_name or "").strip().lower()
        if not normalized:
            return True
        if normalized in {item.strip().lower() for item in self.deny_apps}:
            return False
        allowed = {item.strip().lower() for item in self.allowed_apps if str(item).strip()}
        if not allowed:
            return True
        return normalized in allowed


@dataclass(slots=True)
class FileSystemScope:
    """Filesystem boundaries for write/delete actions."""

    allowed_paths: list[str] = field(default_factory=list)
    deny_paths: list[str] = field(default_factory=list)
    allow_write: bool = True
    allow_delete: bool = False

    def _is_under(self, target: Path, roots: list[str]) -> bool:
        if not roots:
            return False
        for root in roots:
            base = _path_from_value(root)
            if base is None:
                continue
            try:
                target.resolve().relative_to(base.resolve())
                return True
            except Exception:
                continue
        return False

    def allows_write(self, target: Path) -> bool:
        if not self.allow_write:
            return False
        if self._is_under(target, self.deny_paths):
            return False
        if not self.allowed_paths:
            return True
        return self._is_under(target, self.allowed_paths)

    def allows_delete(self, target: Path) -> bool:
        if not self.allow_delete:
            return False
        if self._is_under(target, self.deny_paths):
            return False
        if not self.allowed_paths:
            return True
        return self._is_under(target, self.allowed_paths)


@dataclass(slots=True)
class ToolScope:
    """Scope bundle for one tool family."""

    web: WebScope = field(default_factory=WebScope)
    app: AppScope = field(default_factory=AppScope)
    filesystem: FileSystemScope = field(default_factory=FileSystemScope)


@dataclass(slots=True)
class PermissionProfile:
    """Permission profile resolved for one execution."""

    user_id: str
    tier: PermissionTier = PermissionTier.EXECUTE_WITH_CONFIRM
    run_override: PermissionTier | None = None
    tool_scopes: dict[str, ToolScope] = field(default_factory=dict)

    def effective_tier(self) -> PermissionTier:
        return self.run_override or self.tier


@dataclass(slots=True)
class ActionPreview:
    """Preview object for high-impact actions."""

    action_type: str
    target: str
    change_summary: str
    risk_level: str

    def as_dict(self) -> dict[str, str]:
        return {
            "action_type": self.action_type,
            "target": self.target,
            "change_summary": self.change_summary,
            "risk_level": self.risk_level,
        }


@dataclass(slots=True)
class PreflightDecision:
    """Preflight output for permission checks."""

    allowed: bool
    code: str | None = None
    reason: str | None = None
    preview: ActionPreview | None = None
    requires_confirmation: bool = False


READ_ONLY_CAPABILITIES = {
    "web.extract",
    "web.get_text",
    "web.navigate",
    "web.scroll",
    "web.screenshot",
    "web.wait",
    "eye.observe",
    "memory.read",
}

HIGH_IMPACT_PREFIXES = (
    "web.submit",
    "job.apply",
    "payment.",
    "desktop.delete",
    "fs.delete",
    "settings.",
    "credentials.",
    "web.upload",
)

FILE_WRITE_PREFIXES = (
    "fs.write",
    "desktop.write",
    "desktop.save",
    "cursor.edit",
    "repo.write_file",
    "repo.edit_file",
    "repo.modify_dependency_manifest",
    "repo.modify_protected_config",
    "repo.rename_protected_file",
)

FILE_DELETE_PREFIXES = (
    "fs.delete",
    "desktop.delete",
)

NON_REVERSIBLE_PREFIXES = (
    "web.submit",
    "job.apply",
    "payment.",
    "settings.",
    "credentials.",
)


class PermissionRegistry:
    """In-memory registry for user permission tiers."""

    def __init__(self) -> None:
        self._profiles: dict[str, PermissionProfile] = {}

    def get(self, user_id: str) -> PermissionProfile:
        key = str(user_id or "default")
        profile = self._profiles.get(key)
        if profile is None:
            profile = PermissionProfile(user_id=key)
            self._profiles[key] = profile
        return profile

    def set(self, profile: PermissionProfile) -> None:
        self._profiles[str(profile.user_id or "default")] = profile


class PermissionPreflightChecker:
    """Enforce tier and scope constraints before execution."""

    def check(self, call: CapabilityCall, profile: PermissionProfile) -> PreflightDecision:
        return self._check(call, profile)

    def _check(self, call: CapabilityCall, profile: PermissionProfile, *, verified_review: bool = False) -> PreflightDecision:
        capability = str(call.capability or "").strip()
        params = dict(call.parameters or {})
        metadata = dict(call.context.metadata or {})
        tier = profile.effective_tier()
        preview = self._build_preview(capability, params)
        is_high_impact = preview is not None and preview.risk_level in {"med", "high"}
        requires_confirm = self._requires_confirmation(capability, tier, is_high_impact)

        if tier == PermissionTier.SUGGEST:
            return PreflightDecision(
                allowed=False,
                code="permission_denied",
                reason="Tier SUGGEST forbids direct execution",
                preview=preview,
                requires_confirmation=False,
            )
        if tier == PermissionTier.READ_ONLY and not self._is_read_only(capability):
            return PreflightDecision(
                allowed=False,
                code="permission_denied",
                reason="Tier READ_ONLY blocks non-read capability",
                preview=preview,
            )
        if requires_confirm and not verified_review and not str(call.confirmation_token or "").strip():
            return PreflightDecision(
                allowed=False,
                code="permission_denied",
                reason="Confirmation token required for high-impact or irreversible action",
                preview=preview,
                requires_confirmation=True,
            )
        if bool(metadata.get("ambiguous_action", False)) and not str(
            call.confirmation_token or "",
        ).strip():
            return PreflightDecision(
                allowed=False,
                code="permission_denied",
                reason="Ambiguous action requires explicit confirmation",
                preview=preview,
                requires_confirmation=True,
            )

        budget_reason = self._budget_violation_reason(metadata)
        if budget_reason:
            return PreflightDecision(
                allowed=False,
                code="budget_exhausted",
                reason=budget_reason,
                preview=preview,
            )

        scope_violation = self._check_scope_violation(capability, params, profile)
        if scope_violation:
            return PreflightDecision(
                allowed=False,
                code="scope_violation",
                reason=scope_violation,
                preview=preview,
            )

        return PreflightDecision(allowed=True, preview=preview, requires_confirmation=requires_confirm)

    async def check_reviewed_fill(self, proof: Any) -> bool:
        """Resolve the authenticated server profile; captured metadata only vetoes."""
        from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness  # noqa: PLC0415
        from aria.core.schemas.execution import ExecutionContext  # noqa: PLC0415

        if type(proof) is not ReviewedFillReadiness:
            return False
        try:
            boundary = await proof.boundary_context()
            captured = await proof.inspect_restrictive_metadata()
            if boundary is None or captured is None or captured.get("ambiguous_action") or captured.get("irreversible_action"):
                return False
            owner = boundary["user_id"]
            # The exact authorization is a boolean only inside this checker;
            # never create or propagate a synthetic generic token.
            call = CapabilityCall(capability="web.fill", parameters={"url": boundary["observed_url"]},
                                  context=ExecutionContext(session_id=boundary["session_id"],
                                                           step_id=boundary["step_id"], metadata=captured))
            server_profile = get_permission_registry().get(owner)
            if server_profile.user_id != owner or not self._check(call, server_profile, verified_review=True).allowed:
                return False
            # Preference metadata may add restrictions, not override the
            # independent owner-bound registry's decision.
            local_profile = profile_from_metadata({**captured, "user_id": owner})
            return self._check(call, local_profile, verified_review=True).allowed and await proof.validate_current()
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def _is_read_only(capability: str) -> bool:
        value = capability.strip().lower()
        if value in READ_ONLY_CAPABILITIES:
            return True
        return value.startswith("web.read") or value.startswith("memory.read")

    @staticmethod
    def _requires_confirmation(capability: str, tier: PermissionTier, is_high_impact: bool) -> bool:
        normalized = capability.strip().lower()
        irreversible = any(normalized.startswith(prefix) for prefix in NON_REVERSIBLE_PREFIXES)
        if irreversible:
            return True
        if tier == PermissionTier.EXECUTE_WITH_CONFIRM and is_high_impact:
            return True
        return False

    def _check_scope_violation(
        self,
        capability: str,
        parameters: dict[str, Any],
        profile: PermissionProfile,
    ) -> str | None:
        normalized = capability.strip().lower()
        tool_scope = self._tool_scope_for_capability(normalized, profile)
        is_scoped_write = any(normalized.startswith(prefix) for prefix in FILE_WRITE_PREFIXES)
        if is_scoped_write and tool_scope is None:
            return f"Write capability '{capability}' requires an explicit filesystem scope"
        if tool_scope is None:
            return None

        if normalized.startswith("web."):
            raw_url = str(parameters.get("url") or parameters.get("target") or "")
            domain = _host_from_value(raw_url)
            if not tool_scope.web.allows(domain):
                return f"Web domain '{domain or raw_url}' is outside allowed scope"
            return None

        if normalized.startswith("desktop.") or normalized.startswith("app."):
            app_name = str(
                parameters.get("app")
                or parameters.get("application")
                or parameters.get("process")
                or "",
            )
            if not tool_scope.app.allows(app_name):
                return f"Application '{app_name}' is outside allowed scope"

        target_path = _path_from_value(
            str(
                parameters.get("path")
                or parameters.get("target_path")
                or parameters.get("file_path")
                or "",
            ),
        )
        if target_path is None:
            return None

        if is_scoped_write:
            if not tool_scope.filesystem.allows_write(target_path):
                return f"Write path '{target_path}' is outside allowed scope"
        if any(normalized.startswith(prefix) for prefix in FILE_DELETE_PREFIXES):
            if not tool_scope.filesystem.allows_delete(target_path):
                return f"Delete path '{target_path}' is outside allowed scope"
        return None

    @staticmethod
    def _budget_violation_reason(metadata: dict[str, Any]) -> str | None:
        def _as_int(value: Any) -> int | None:
            try:
                return int(value)
            except (TypeError, ValueError):
                return None

        remaining_tool_calls = _as_int(metadata.get("remaining_tool_calls"))
        if remaining_tool_calls is not None and remaining_tool_calls <= 0:
            return "No tool call budget remaining"

        remaining_steps = _as_int(metadata.get("remaining_steps"))
        if remaining_steps is not None and remaining_steps <= 0:
            return "No step budget remaining"

        remaining_seconds = _as_int(metadata.get("remaining_time_seconds"))
        if remaining_seconds is not None and remaining_seconds <= 0:
            return "No wall-clock budget remaining"

        return None

    @staticmethod
    def _tool_scope_for_capability(
        capability: str,
        profile: PermissionProfile,
    ) -> ToolScope | None:
        if capability.startswith("web."):
            return profile.tool_scopes.get("web")
        if capability.startswith("desktop.") or capability.startswith("app."):
            return profile.tool_scopes.get("windows")
        if capability.startswith(("fs.", "repo.", "git.")) or "path" in capability:
            return profile.tool_scopes.get("filesystem")
        return profile.tool_scopes.get("default")

    @staticmethod
    def _build_preview(capability: str, parameters: dict[str, Any]) -> ActionPreview | None:
        normalized = capability.strip().lower()
        is_high_impact = any(normalized.startswith(prefix) for prefix in HIGH_IMPACT_PREFIXES)
        if not is_high_impact:
            return None

        target = str(
            parameters.get("url")
            or parameters.get("path")
            or parameters.get("target")
            or parameters.get("app")
            or "unknown",
        )
        summary = f"{capability} with {json.dumps(parameters, ensure_ascii=False, default=str)[:180]}"
        risk_level = "high" if any(normalized.startswith(prefix) for prefix in NON_REVERSIBLE_PREFIXES) else "med"
        return ActionPreview(
            action_type=capability,
            target=target,
            change_summary=summary,
            risk_level=risk_level,
        )


@dataclass(slots=True)
class RollbackToken:
    """Rollback token for best-effort file restoration."""

    capability: str
    target_path: str
    backup_path: str | None = None
    deleted_to_quarantine: str | None = None


class RollbackManager:
    """Best-effort rollback for file operations."""

    def __init__(self, base_dir: str = "data/runtime_rollback") -> None:
        self._base_dir = Path(base_dir)
        self._backup_dir = self._base_dir / "backups"
        self._quarantine_dir = self._base_dir / "quarantine"
        self._backup_dir.mkdir(parents=True, exist_ok=True)
        self._quarantine_dir.mkdir(parents=True, exist_ok=True)

    def prepare(self, capability: str, parameters: dict[str, Any]) -> RollbackToken | None:
        normalized = capability.strip().lower()
        raw_path = str(
            parameters.get("path")
            or parameters.get("target_path")
            or parameters.get("file_path")
            or "",
        )
        target = _path_from_value(raw_path)
        if target is None:
            return None

        token = RollbackToken(capability=capability, target_path=str(target))
        if any(normalized.startswith(prefix) for prefix in FILE_WRITE_PREFIXES):
            if target.exists() and target.is_file():
                stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
                backup_name = f"{stamp}_{target.name}.bak"
                backup_path = self._backup_dir / backup_name
                shutil.copy2(target, backup_path)
                token.backup_path = str(backup_path)
            return token

        if any(normalized.startswith(prefix) for prefix in FILE_DELETE_PREFIXES):
            if target.exists() and target.is_file():
                stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
                quarantined = self._quarantine_dir / f"{stamp}_{target.name}"
                shutil.copy2(target, quarantined)
                token.deleted_to_quarantine = str(quarantined)
            return token
        return None

    def rollback(self, token: RollbackToken) -> bool:
        target = _path_from_value(token.target_path)
        if target is None:
            return False

        if token.backup_path:
            backup = _path_from_value(token.backup_path)
            if backup and backup.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup, target)
                return True
        if token.deleted_to_quarantine:
            quarantined = _path_from_value(token.deleted_to_quarantine)
            if quarantined and quarantined.exists() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(quarantined), str(target))
                return True
        return False

    def finalize(self, token: RollbackToken) -> None:
        if token.backup_path:
            backup = _path_from_value(token.backup_path)
            if backup and backup.exists():
                try:
                    backup.unlink()
                except Exception as exc:  # noqa: BLE001
                    logger.debug("Failed to cleanup backup", path=str(backup), error=str(exc))


def profile_from_metadata(metadata: dict[str, Any]) -> PermissionProfile:
    """Build permission profile from execution metadata."""
    user_id = str(metadata.get("user_id") or "default")
    prefs = metadata.get("user_preferences")
    prefs_map = prefs if isinstance(prefs, dict) else {}
    tier = _normalize_tier(str(prefs_map.get("permission_tier") or "EXECUTE_WITH_CONFIRM"))
    run_override_raw = prefs_map.get("run_permission_tier")
    run_override = _normalize_tier(str(run_override_raw)) if run_override_raw else None

    scopes_raw = prefs_map.get("tool_scopes")
    scopes_map = scopes_raw if isinstance(scopes_raw, dict) else {}
    tool_scopes: dict[str, ToolScope] = {}
    for key, raw_scope in scopes_map.items():
        if not isinstance(raw_scope, dict):
            continue
        web_raw = raw_scope.get("web") if isinstance(raw_scope.get("web"), dict) else {}
        app_raw = raw_scope.get("app") if isinstance(raw_scope.get("app"), dict) else {}
        fs_raw = raw_scope.get("filesystem") if isinstance(raw_scope.get("filesystem"), dict) else {}
        tool_scopes[str(key)] = ToolScope(
            web=WebScope(
                allowed_domains=[str(item) for item in web_raw.get("allowed_domains", [])],
                deny_domains=[str(item) for item in web_raw.get("deny_domains", [])],
            ),
            app=AppScope(
                allowed_apps=[str(item) for item in app_raw.get("allowed_apps", [])],
                deny_apps=[str(item) for item in app_raw.get("deny_apps", [])],
            ),
            filesystem=FileSystemScope(
                allowed_paths=[str(item) for item in fs_raw.get("allowed_paths", [])],
                deny_paths=[str(item) for item in fs_raw.get("deny_paths", [])],
                allow_write=bool(fs_raw.get("allow_write", True)),
                allow_delete=bool(fs_raw.get("allow_delete", False)),
            ),
        )
    return PermissionProfile(
        user_id=user_id,
        tier=tier,
        run_override=run_override,
        tool_scopes=tool_scopes,
    )


def workspace_root_from_permission_profile(profile: PermissionProfile) -> str | None:
    """Resolve one workspace root from filesystem scopes when available."""
    for scope in profile.tool_scopes.values():
        for raw_path in scope.filesystem.allowed_paths:
            candidate = _path_from_value(raw_path)
            if candidate is None:
                continue
            try:
                return str(candidate.resolve())
            except Exception:
                return str(candidate)
    return None


def ensure_workspace_root_from_metadata(
    metadata: dict[str, Any] | None,
    *,
    permission_profile: PermissionProfile | None = None,
) -> dict[str, Any]:
    """Backfill workspace_root from permission scopes for downstream guards."""
    normalized = dict(metadata or {})
    if str(normalized.get("workspace_root") or "").strip():
        return normalized
    profile = permission_profile or profile_from_metadata(normalized)
    workspace_root = workspace_root_from_permission_profile(profile)
    if workspace_root:
        normalized["workspace_root"] = workspace_root
    return normalized


_permission_registry: PermissionRegistry | None = None
_preflight_checker: PermissionPreflightChecker | None = None
_rollback_manager: RollbackManager | None = None


def get_permission_registry() -> PermissionRegistry:
    """Get singleton permission registry."""
    global _permission_registry  # noqa: PLW0603
    if _permission_registry is None:
        _permission_registry = PermissionRegistry()
    return _permission_registry


def get_permission_preflight_checker() -> PermissionPreflightChecker:
    """Get singleton preflight checker."""
    global _preflight_checker  # noqa: PLW0603
    if _preflight_checker is None:
        _preflight_checker = PermissionPreflightChecker()
    return _preflight_checker


def get_rollback_manager() -> RollbackManager:
    """Get singleton rollback manager."""
    global _rollback_manager  # noqa: PLW0603
    if _rollback_manager is None:
        _rollback_manager = RollbackManager()
    return _rollback_manager
