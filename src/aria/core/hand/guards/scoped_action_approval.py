"""One-use, exact action approval for an active authenticated runtime.

This is the authorization primitive; it does not dispatch browser actions or
make browser transport a security boundary. Its trusted caller must observe the
actual page URL and normalized execution parameters, not planner metadata.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import time
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from aria.core.hand.guards.ssrf_guard import SSRFGuard
from aria.core.task_scope import TaskRuntimeScope, active_task_scope, current_task_scope

REVIEW_KIND = "scoped_web_action_review"
_SERVICE = "scoped_web_action_approval"
# Uploads need immutable file contents; autonomous delegation has nested
# side effects. Neither can be authorized by this parameter-only primitive.
_SUPPORTED = frozenset({"web.click", "web.fill", "web.select"})


def _digest(value: Any) -> str:
    def validate(item: Any) -> None:
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise ValueError("non_string_parameter_key")
            for child in item.values():
                validate(child)
        elif isinstance(item, list):
            for child in item:
                validate(child)
        elif item is not None and type(item) not in {str, int, float, bool}:
            raise ValueError("non_json_parameter")

    validate(value)
    code = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class ScopedActionBinding:
    binding_id: str
    owner_id: str
    session_id: str
    step_id: str
    capability: str
    canonical_url: str
    parameters_sha256: str
    review_preview_id: str | None = None

    @classmethod
    def create(cls, scope: TaskRuntimeScope, step_id: str, capability: str,
               observed_url: str, parameters: dict[str, Any], review_preview_id: str | None = None) -> ScopedActionBinding:
        if not isinstance(step_id, str) or not step_id.strip() or capability not in _SUPPORTED:
            raise ValueError("unsupported_scoped_action")
        if not isinstance(observed_url, str) or not isinstance(parameters, dict):
            raise ValueError("invalid_action_parameters")
        verdict = SSRFGuard.evaluate(observed_url)
        if not verdict.allowed or not verdict.canonical_url or not verdict.canonical_host:
            raise ValueError("unverified_action_destination")
        # Require a full observed HTTP(S) URL rather than a bare user/domain hint.
        if not str(observed_url).startswith(("https://", "http://")):
            raise ValueError("unverified_action_destination")
        if review_preview_id is not None and (capability != "web.fill" or not isinstance(review_preview_id, str) or not review_preview_id.strip()):
            raise ValueError("unsupported_private_preview")
        return cls(str(uuid4()), scope.user_id, scope.session_id, step_id, capability,
                   verdict.canonical_url, _digest(parameters), review_preview_id)

    def context(self) -> dict[str, str]:
        result = {"binding_id": self.binding_id, "owner_id": self.owner_id, "session_id": self.session_id,
                  "step_id": self.step_id, "capability": self.capability, "canonical_url": self.canonical_url,
                  "parameters_sha256": self.parameters_sha256}
        if self.review_preview_id is not None:
            result["review_preview_id"] = self.review_preview_id
        return result

    def matches_action(self, scope: TaskRuntimeScope, step_id: str, capability: str,
                       observed_url: str, parameters: dict[str, Any]) -> bool:
        try:
            fresh = self.create(scope, step_id, capability, observed_url, parameters, self.review_preview_id)
        except (ValueError, TypeError, RecursionError, UnicodeError):
            return False
        current, expected = fresh.context(), self.context()
        current.pop("binding_id")
        expected.pop("binding_id")
        return current == expected


class ScopedActionApprovals:
    """One pending challenge per live scope; a durable CAS burns the approval."""

    def __init__(self, scope: TaskRuntimeScope) -> None:
        self._scope = scope
        self._lock = asyncio.Lock()
        self._pending: ScopedActionBinding | None = None

    def _active(self) -> bool:
        return current_task_scope() is self._scope and active_task_scope(self._scope.session_id) is self._scope

    async def issue(self, *, step_id: str, capability: str, observed_url: str,
                    parameters: dict[str, Any], review_preview_id: str | None = None) -> dict[str, Any]:
        async with self._lock:
            if not self._active():
                raise RuntimeError("action_approval_scope_invalid")
            binding = ScopedActionBinding.create(self._scope, step_id, capability, observed_url, parameters, review_preview_id)
            self._pending = binding
            return {"step_id": step_id, "capability": capability, "scoped_action_binding": binding.context()}

    def owns_challenge(self, context: Any) -> bool:
        binding = self._pending
        return bool(self._active() and binding is not None and isinstance(context, dict)
                    and context.get("scoped_action_binding") == binding.context()
                    and context.get("step_id") == binding.step_id and context.get("capability") == binding.capability)

    def matches_live_binding(self, context: Any) -> bool:
        """Check exact current challenge without granting an execution scope.

        The authenticated HTTP preview route does not inherit the task's
        ContextVar. This read-only check is not execution authorization.
        """
        binding = self._pending
        return bool(active_task_scope(self._scope.session_id) is self._scope
                    and binding is not None and context == binding.context())

    async def revoke(self, binding_id: str) -> None:
        """Revoke only the exact pending generation, never a newer review."""
        async with self._lock:
            if current_task_scope() is not self._scope:
                raise RuntimeError("action_approval_scope_invalid")
            if self._pending is not None and self._pending.binding_id == binding_id:
                self._pending = None

    async def ready(self, store: Any, *, request_id: str, step_id: str, capability: str,
                    observed_url: str, parameters: dict[str, Any]) -> bool:
        """Advisory, non-consuming readiness; never authority for browser dispatch.

        Independent guards may inspect readiness. Only consume()'s backend CAS
        can authorize one action, and it repeats all owner/binding/expiry checks.
        """
        async with self._lock:
            binding = self._pending
            if (not self._active() or not request_id or binding is None
                    or not binding.matches_action(self._scope, step_id, capability, observed_url, parameters)):
                return False
            try:
                task = await store.get_session_state(self._scope.session_id)
                record = await store.get_session_state(f"hitl:{self._scope.session_id}")
                if not self._active() or not isinstance(task, dict) or not isinstance(record, dict):
                    return False
                request = record.get("request")
                response = record.get("response")
                if not isinstance(request, dict) or not isinstance(response, dict):
                    return False
                context = request.get("context")
                if not isinstance(context, dict):
                    return False
                expiry_raw = record.get("expires_at")
                if type(expiry_raw) not in {int, float} or not math.isfinite(expiry_raw):
                    return False
                return (
                    str(task.get("owner_id") or task.get("user_id") or "") == self._scope.user_id
                    and record.get("owner_id") == self._scope.user_id
                    and record.get("status") == "responded"
                    and record.get("decision_state") == "approved"
                    and "scoped_action_consumed" not in record
                    and request.get("reason") == REVIEW_KIND
                    and request.get("request_id") == request_id
                    and response.get("request_id") == request_id
                    and response.get("action") == "approve"
                    and (binding.review_preview_id is None or response.get("scoped_preview_verified") == binding.review_preview_id)
                    and context.get("scoped_action_binding") == binding.context()
                    and context.get("step_id") == step_id
                    and context.get("capability") == capability
                    and expiry_raw > time.time()
                )
            except Exception:  # noqa: BLE001
                return False

    async def consume(self, store: Any, *, request_id: str, step_id: str, capability: str,
                      observed_url: str, parameters: dict[str, Any]) -> bool:
        async with self._lock:
            binding = self._pending
            if (not self._active() or not request_id or binding is None
                    or not binding.matches_action(self._scope, step_id, capability, observed_url, parameters)):
                return False
            try:
                # CAS checks the persisted request, action, owner, binding,
                # explicit approval, expiry and consumption in one transaction.
                outcome = await store.consume_scoped_action_approval(
                    self._scope.session_id, request_id, self._scope.user_id, binding.context())
            except Exception:  # noqa: BLE001
                return False
            if not outcome or not self._active():
                return False
            self._pending = None
            return True


def get_scoped_action_approvals() -> ScopedActionApprovals:
    scope = current_task_scope()
    if scope is None or active_task_scope(scope.session_id) is not scope:
        raise RuntimeError("action_approval_scope_invalid")
    return scope.service(_SERVICE, lambda: ScopedActionApprovals(scope))


def matches_live_scoped_binding(scope: TaskRuntimeScope, binding: Any) -> bool:
    manager = scope.services.get(_SERVICE)
    return isinstance(manager, ScopedActionApprovals) and manager.matches_live_binding(binding)


async def revoke_scoped_binding(scope: TaskRuntimeScope, binding_id: str) -> None:
    manager = scope.services.get(_SERVICE)
    if isinstance(manager, ScopedActionApprovals):
        await manager.revoke(binding_id)
