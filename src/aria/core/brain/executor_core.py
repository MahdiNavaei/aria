"""Core execution utilities shared by Brain executor flows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from aria.core.brain.capability_specs import (
    CapabilitySpec,
    SideEffectLevel,
    get_capability_spec_registry,
)
from aria.core.hand.guards.domain_guard import RuntimeDomainGuard
from aria.core.safety import DomainAction, get_domain_policy
from aria.core.schemas.execution import (
    ErrorCategory,
    ExecutionConfig,
    ExecutionError,
)
from aria.core.task_scope import current_task_scope


@dataclass(slots=True, frozen=True)
class DomainGuardResult:
    """Result of runtime destination checks after capability execution."""

    allowed: bool
    require_human: bool = False
    reason: str = ""
    error_code: str = ""
    url: str | None = None


class ExecutorCore:
    """Schema-first validation and runtime safety helpers for executor."""

    _READ_ONLY_CAPABILITIES = {
        "web.extract",
        "web.screenshot",
        "web.get_text",
        "web.scroll",
        "web.wait",
    }
    _BLOCKED_SCHEMES = {"file"}
    _NETWORK_SCHEMES = {"http", "https"}
    _BLOCKED_HOSTS = {
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "::1",
        "169.254.169.254",
        "metadata.google.internal",
    }

    def __init__(self) -> None:
        self._registry = get_capability_spec_registry()
        self._domain_policy = get_domain_policy()

    def get_spec(self, capability_id: str) -> CapabilitySpec | None:
        """Fetch capability contract for one capability id."""
        return self._registry.get(capability_id)

    def validate_step(
        self,
        capability_id: str,
        parameters: dict[str, Any] | None,
    ) -> tuple[CapabilitySpec | None, dict[str, Any], ExecutionError | None]:
        """Validate one planned capability step against registry schema."""
        validation = self._registry.validate(capability_id, parameters or {})
        if not validation.ok:
            return (
                None,
                {},
                ExecutionError(
                    code=str(validation.error_code or "validation_error").upper(),
                    message=str(validation.error_message or "Capability validation failed"),
                    recoverable=True,
                    category=ErrorCategory.VALIDATION,
                    details=validation.details,
                ),
            )
        spec = self._registry.get(capability_id)
        if spec is None:
            return (
                None,
                {},
                ExecutionError(
                    code="UNKNOWN_CAPABILITY",
                    message=f"Unknown capability: {capability_id}",
                    recoverable=True,
                    category=ErrorCategory.VALIDATION,
                    details={"capability_id": capability_id},
                ),
            )
        return spec, validation.normalized_params, None

    @staticmethod
    def coerce_execution_config(raw: ExecutionConfig | dict[str, Any] | None) -> ExecutionConfig | None:
        """Coerce arbitrary config payload into ExecutionConfig."""
        if raw is None:
            return None
        if isinstance(raw, ExecutionConfig):
            return raw
        if isinstance(raw, dict):
            try:
                return ExecutionConfig.model_validate(raw)
            except Exception:  # noqa: BLE001
                return None
        return None

    def resolve_execution_config(
        self,
        *,
        spec: CapabilitySpec | None,
        step_execution_config: ExecutionConfig | dict[str, Any] | None,
    ) -> ExecutionConfig:
        """Resolve execution config from spec defaults + optional step override."""
        base = (
            spec.default_execution_config.model_copy(deep=True)
            if spec is not None
            else ExecutionConfig()
        )
        override = self.coerce_execution_config(step_execution_config)
        if override is None:
            return base
        return override.model_copy(deep=True)

    @classmethod
    def should_default_require_human(
        cls,
        *,
        spec: CapabilitySpec | None,
        user_preferences: dict[str, Any] | None,
    ) -> bool:
        """Compute default HITL requirement for one step."""
        if spec is None:
            return False
        if bool(spec.default_requires_human):
            return True
        prefs = dict(user_preferences or {})
        enforce_side_effect_human = bool(
            prefs.get("require_human_for_side_effects")
            or prefs.get("enforce_human_for_side_effects"),
        )
        if not enforce_side_effect_human:
            return False
        return spec.side_effect_level in {SideEffectLevel.WRITE, SideEffectLevel.SUBMIT}

    @classmethod
    def extract_runtime_url(cls, payload: dict[str, Any] | None) -> str | None:
        """Extract a destination URL from capability result payload."""
        if not isinstance(payload, dict):
            return None
        for key in ("url", "page_url", "current_url"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    @classmethod
    def _is_user_approved_domain(cls, *, url: str, approved_domains: list[str]) -> bool:
        try:
            host = str(urlparse(url).hostname or "").strip().lower()
        except Exception:
            return False
        host = host.replace("www.", "")
        if not host:
            return False
        normalized_approved = []
        for item in approved_domains:
            candidate = str(item or "").strip().lower().replace("www.", "")
            if candidate:
                normalized_approved.append(candidate)
        return any(host == item or host.endswith(f".{item}") for item in normalized_approved)

    @classmethod
    def _is_local_or_metadata_url(cls, url: str) -> tuple[bool, str]:
        candidate = str(url or "").strip()
        parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
        scheme = str(parsed.scheme or "").strip().lower()
        host = str(parsed.hostname or "").strip().lower()
        if scheme in cls._BLOCKED_SCHEMES:
            return True, f"Blocked scheme: {scheme}"
        if host in cls._BLOCKED_HOSTS:
            return True, f"Blocked local/metadata host: {host}"
        return False, ""

    def enforce_runtime_destination(
        self,
        *,
        domain: str,
        capability: str,
        result_payload: dict[str, Any] | None,
        runtime_url: str | None = None,
        approved_domains: list[str],
        automation_mode: bool,
    ) -> DomainGuardResult:
        """Enforce destination/domain safety after runtime action effects."""
        if not str(capability or "").startswith("web."):
            return DomainGuardResult(allowed=True)

        runtime_url = str(runtime_url or "").strip() or self.extract_runtime_url(result_payload)
        scope = current_task_scope()
        if scope is not None:
            # Authenticated execution uses the same canonical policy wall as
            # Hand, not the legacy goal-derived bypass below. The caller's
            # domains are only a narrowing hint, never a new authority.
            verdict = RuntimeDomainGuard(self._domain_policy).evaluate(
                url=runtime_url,
                capability=capability,
                domain_context=domain,
                approved_domains=approved_domains,
                session_id=scope.session_id,
                step_id="brain_runtime",
            )
            return DomainGuardResult(
                allowed=verdict.allowed,
                require_human=verdict.require_human and not automation_mode,
                reason=verdict.reason,
                error_code=verdict.error_code or "",
                url=verdict.canonical_url or runtime_url,
            )
        if not runtime_url:
            return DomainGuardResult(allowed=True)

        blocked, blocked_reason = self._is_local_or_metadata_url(runtime_url)
        if blocked:
            return DomainGuardResult(
                allowed=False,
                require_human=False,
                reason=blocked_reason,
                error_code="blocked_runtime_destination",
                url=runtime_url,
            )

        parsed_runtime = urlparse(runtime_url if "://" in runtime_url else runtime_url)
        runtime_scheme = str(parsed_runtime.scheme or "").strip().lower()
        runtime_host = str(parsed_runtime.hostname or "").strip().lower()
        # Ignore transient non-network locations (e.g. about:blank).
        if runtime_scheme and runtime_scheme not in self._NETWORK_SCHEMES:
            return DomainGuardResult(allowed=True, url=runtime_url)
        if runtime_scheme in self._NETWORK_SCHEMES and not runtime_host:
            return DomainGuardResult(allowed=True, url=runtime_url)

        policy = self._domain_policy.check(runtime_url, domain)
        approved = self._is_user_approved_domain(url=runtime_url, approved_domains=approved_domains)

        if policy.action == DomainAction.REQUIRE_HUMAN and not approved:
            if automation_mode:
                return DomainGuardResult(
                    allowed=False,
                    require_human=False,
                    reason=policy.reason,
                    error_code="runtime_domain_requires_human",
                    url=runtime_url,
                )
            return DomainGuardResult(
                allowed=False,
                require_human=True,
                reason=policy.reason,
                error_code="runtime_domain_requires_human",
                url=runtime_url,
            )

        if not policy.allowed and not approved:
            return DomainGuardResult(
                allowed=False,
                require_human=False,
                reason=policy.reason,
                error_code="runtime_domain_blocked",
                url=runtime_url,
            )

        if policy.action == DomainAction.READ_ONLY and capability not in self._READ_ONLY_CAPABILITIES:
            return DomainGuardResult(
                allowed=False,
                require_human=False,
                reason=f"Read-only domain cannot run capability '{capability}'",
                error_code="runtime_domain_read_only",
                url=runtime_url,
            )

        return DomainGuardResult(allowed=True, url=runtime_url)
