"""Owner-only, worker-local text-fill preview; no raw values in generic HITL events."""
from __future__ import annotations

import copy
import hashlib
import hmac
import math
import secrets
import time
from dataclasses import dataclass
from typing import Any

from aria.core.hand.guards.scoped_action_approval import REVIEW_KIND, matches_live_scoped_binding
from aria.core.task_scope import TaskRuntimeScope, active_task_scope, current_task_scope

_SERVICE = "scoped_text_fill_private_preview"


@dataclass(frozen=True, slots=True, repr=False)
class _PrivatePreview:
    scope: TaskRuntimeScope
    binding: dict[str, str]
    content: dict[str, str]
    key: bytes

    def token(self, request_id: str) -> str:
        return hmac.new(self.key, request_id.encode("utf-8"), hashlib.sha256).hexdigest()


def register_text_fill_preview(scope: TaskRuntimeScope, challenge: dict[str, Any], content: dict[str, str]) -> None:
    binding = challenge.get("scoped_action_binding")
    if (current_task_scope() is not scope or active_task_scope(scope.session_id) is not scope
            or not isinstance(binding, dict) or not binding.get("review_preview_id")
            or binding.get("owner_id") != scope.user_id or binding.get("session_id") != scope.session_id
            or not matches_live_scoped_binding(scope, binding)):
        raise RuntimeError("review_scope_invalid")
    scope.services[_SERVICE] = _PrivatePreview(scope, copy.deepcopy(binding), copy.deepcopy(content), secrets.token_bytes(32))


def revoke_text_fill_preview(scope: TaskRuntimeScope, preview_id: str) -> None:
    if current_task_scope() is not scope:
        raise RuntimeError("review_scope_invalid")
    preview = scope.services.get(_SERVICE)
    if isinstance(preview, _PrivatePreview) and preview.binding.get("review_preview_id") == preview_id:
        scope.services.pop(_SERVICE, None)


async def _verified_pending_preview(store: Any, *, session_id: str, request_id: str, principal_id: str) -> _PrivatePreview | None:
    """Only a live, owned, pending, exact review may expose its in-memory preview."""
    if not session_id or not request_id or not principal_id:
        return None
    scope = active_task_scope(session_id)
    if scope is None or scope.user_id != principal_id:
        return None
    preview = scope.services.get(_SERVICE)
    if not isinstance(preview, _PrivatePreview) or preview.scope is not scope:
        return None
    try:
        task = await store.get_session_state(session_id)
        record = await store.get_session_state(f"hitl:{session_id}")
        if not isinstance(task, dict) or not isinstance(record, dict):
            return None
        request = record.get("request")
        context = request.get("context") if isinstance(request, dict) else None
        expiry = record.get("expires_at")
        if (str(task.get("owner_id") or task.get("user_id") or "") != principal_id
                or record.get("owner_id") != principal_id or record.get("status") != "pending"
                or record.get("decision_state") != "waiting" or type(expiry) not in {int, float}
                or not math.isfinite(expiry) or expiry <= time.time()
                or not isinstance(request, dict) or request.get("request_id") != request_id
                or request.get("reason") != REVIEW_KIND or not isinstance(context, dict)
                or context.get("scoped_action_binding") != preview.binding
                or context.get("step_id") != preview.binding.get("step_id")
                or context.get("capability") != "web.fill"
                or active_task_scope(session_id) is not scope or scope.services.get(_SERVICE) is not preview
                or not matches_live_scoped_binding(scope, preview.binding)):
            return None
        return preview
    except Exception:  # noqa: BLE001
        return None


async def get_pending_text_fill_preview(store: Any, *, session_id: str, request_id: str, principal_id: str) -> dict[str, str] | None:
    preview = await _verified_pending_preview(store, session_id=session_id, request_id=request_id, principal_id=principal_id)
    if preview is None:
        return None
    return {**preview.content, "review_token": preview.token(request_id)}


async def validate_text_fill_preview_token(store: Any, *, session_id: str, request_id: str,
                                          principal_id: str, token: Any, preview_id: str) -> bool:
    if not isinstance(token, str) or len(token) != 64 or not token.isascii():
        return False
    preview = await _verified_pending_preview(store, session_id=session_id, request_id=request_id, principal_id=principal_id)
    return bool(preview is not None and preview.binding.get("review_preview_id") == preview_id
                and hmac.compare_digest(preview.token(request_id), token))
