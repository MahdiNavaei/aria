"""Optional remote runner delegation (Phase5)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable
from uuid import uuid4

from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.hand.capability import CapabilityResult
from aria.core.schemas.execution import CapabilityCall


@dataclass(slots=True)
class RemoteRunnerRequest:
    """Sanitized request payload forwarded to remote runner."""

    remote_run_id: str
    capability: str
    parameters: dict[str, Any]
    context: dict[str, Any]


@dataclass(slots=True)
class RemoteRunnerResponse:
    """Remote runner response payload."""

    success: bool
    result: CapabilityResult
    remote_run_id: str
    runner_identity: str = "local.inproc"
    receipt_signature: str = ""


class RemoteRunnerConfigurationError(RuntimeError):
    """Raised when remote-runner configuration is unsafe for current environment."""


@dataclass(slots=True)
class RemoteRunnerPolicyDecision:
    """Result of runtime policy validation for remote-runner usage."""

    allowed: bool
    reason_code: str
    details: dict[str, Any]


def validate_remote_runner_policy(*, settings_obj: Any | None = None) -> RemoteRunnerPolicyDecision:  # noqa: ANN401
    """Validate remote-runner configuration with production allowlist fail-closed semantics."""

    settings_value = settings_obj or get_settings()
    env_name = str(getattr(settings_value, "env", "") or "").strip().lower()
    cfg = settings_value.tooling_execution.remote_runner
    if not cfg.enabled:
        return RemoteRunnerPolicyDecision(
            allowed=True,
            reason_code="remote_runner_disabled",
            details={"env": env_name},
        )

    allowlist = [item.strip() for item in cfg.allowed_runner_identities if str(item).strip()]
    is_prod = env_name in {"prod", "production"}
    if is_prod and cfg.enforce_allowlist_in_production and not allowlist:
        if cfg.disable_when_allowlist_missing:
            cfg.enabled = False
            return RemoteRunnerPolicyDecision(
                allowed=True,
                reason_code="remote_runner_disabled_missing_allowlist",
                details={"env": env_name, "disabled": True},
            )
        return RemoteRunnerPolicyDecision(
            allowed=False,
            reason_code="remote_runner_allowlist_required_in_production",
            details={
                "env": env_name,
                "required": True,
                "allowed_runner_identities": allowlist,
                "remediation": "Set TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES or disable remote runner.",
            },
        )

    return RemoteRunnerPolicyDecision(
        allowed=True,
        reason_code="remote_runner_policy_valid",
        details={"env": env_name, "allowed_runner_identities_count": len(allowlist)},
    )


def enforce_remote_runner_startup_policy(*, settings_obj: Any | None = None) -> None:  # noqa: ANN401
    """Raise when production remote-runner policy is unsafe."""

    decision = validate_remote_runner_policy(settings_obj=settings_obj)
    if decision.allowed:
        return
    msg = (
        "Remote runner policy validation failed: "
        f"{decision.reason_code}. remediation={decision.details.get('remediation', '')}"
    )
    raise RemoteRunnerConfigurationError(msg)


class InProcessRemoteRunner:
    """Deterministic in-process remote runner backend (default)."""

    async def execute(
        self,
        request: RemoteRunnerRequest,
        execute_fn: Callable[[str, dict[str, Any], dict[str, Any]], Awaitable[CapabilityResult]],
    ) -> RemoteRunnerResponse:
        result = await execute_fn(request.capability, request.parameters, request.context)
        return RemoteRunnerResponse(
            success=result.success,
            result=result,
            remote_run_id=request.remote_run_id,
            runner_identity="local.inproc",
            receipt_signature=f"receipt:{request.remote_run_id}",
        )


class RemoteRunnerGateway:
    """Remote runner dispatcher behind config flag."""

    def __init__(self) -> None:
        enforce_remote_runner_startup_policy()
        self._runner = InProcessRemoteRunner()

    def should_delegate(self, call: CapabilityCall) -> bool:
        if is_feature_enabled("PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER"):
            return False
        cfg = get_settings().tooling_execution.remote_runner
        if not cfg.enabled:
            return False
        capability = str(call.capability or "").strip().lower()
        allowed = {item.strip().lower() for item in cfg.delegate_capabilities if item.strip()}
        return capability in allowed

    def validate_receipt(self, response: RemoteRunnerResponse) -> tuple[bool, str]:
        """Validate runner identity and signed receipt requirements."""

        policy = validate_remote_runner_policy()
        if not policy.allowed:
            return False, policy.reason_code

        cfg = get_settings().tooling_execution.remote_runner
        identity = str(response.runner_identity or "").strip()
        expected_identity = str(cfg.expected_runner_identity or "").strip()
        if expected_identity and identity and identity != expected_identity:
            return False, "remote_runner_identity_mismatch"
        if cfg.require_mtls:
            if not self._has_mtls_material(cfg):
                return False, "remote_runner_mtls_required"
        allowed = {item.strip() for item in cfg.allowed_runner_identities if item.strip()}
        if allowed and identity not in allowed:
            return False, "remote_runner_identity_not_allowlisted"
        if not str(response.receipt_signature or "").strip():
            return False, "remote_runner_receipt_missing_signature"
        return True, "remote_runner_receipt_valid"

    async def execute(
        self,
        *,
        call: CapabilityCall,
        execute_fn: Callable[[str, dict[str, Any], dict[str, Any]], Awaitable[CapabilityResult]],
    ) -> RemoteRunnerResponse:
        self._enforce_preflight_identity_policy()
        self._enforce_transport_security()
        payload = RemoteRunnerRequest(
            remote_run_id=f"rr_{uuid4().hex[:12]}",
            capability=str(call.capability),
            parameters=dict(call.parameters or {}),
            context={
                "session_id": call.context.session_id,
                "trace_id": call.context.trace_id,
                "step_id": call.context.step_id,
                "attempt": call.context.attempt,
                "metadata": dict(call.context.metadata or {}),
            },
        )
        response = await self._runner.execute(payload, execute_fn)
        ok, reason_code = self.validate_receipt(response)
        if not ok:
            msg = f"Remote runner receipt validation failed: {reason_code}"
            raise RuntimeError(msg)
        return response

    @staticmethod
    def _has_mtls_material(cfg: Any) -> bool:  # noqa: ANN401
        cert = str(cfg.mtls_client_cert_path or "").strip()
        key = str(cfg.mtls_client_key_path or "").strip()
        ca = str(cfg.mtls_ca_cert_path or "").strip()
        if not cert or not key or not ca:
            return False
        return Path(cert).exists() and Path(key).exists() and Path(ca).exists()

    def _enforce_transport_security(self) -> None:
        cfg = get_settings().tooling_execution.remote_runner
        if cfg.require_mtls and not self._has_mtls_material(cfg):
            msg = "Remote runner delegation requires mTLS certificate material"
            raise RuntimeError(msg)

    def _enforce_preflight_identity_policy(self) -> None:
        """Fail before execution if expected identity cannot pass allowlist policy."""

        cfg = get_settings().tooling_execution.remote_runner
        allowed = {item.strip() for item in cfg.allowed_runner_identities if item.strip()}
        if not allowed:
            return
        expected_identity = str(cfg.expected_runner_identity or "").strip()
        if not expected_identity:
            msg = "Remote runner expected identity is required when allowlist is configured"
            raise RuntimeError(msg)
        if expected_identity not in allowed:
            msg = (
                "Remote runner preflight blocked: expected runner identity is not allowlisted "
                f"(expected={expected_identity})"
            )
            raise RuntimeError(msg)


_GATEWAY: RemoteRunnerGateway | None = None


def get_remote_runner_gateway() -> RemoteRunnerGateway:
    """Return singleton remote runner gateway."""

    global _GATEWAY  # noqa: PLW0603
    if _GATEWAY is None:
        _GATEWAY = RemoteRunnerGateway()
    return _GATEWAY
