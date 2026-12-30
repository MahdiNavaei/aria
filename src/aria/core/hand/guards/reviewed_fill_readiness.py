"""Non-consuming internal proof for one exact, lease-bound reviewed fill.

This proof does not authorize dispatch by itself. Each guard validates it
against live worker state, including the durable approval and current page.
No public request schema or model metadata can create or serialize it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aria.adapters.redis import get_state_store
from aria.core.hand.guards.scoped_text_fill_target import PreparedTextFill
from aria.core.task_scope import (
    PREPARED_TEXT_FILL_SERVICE,
    REVIEWED_FILL_READINESS_SERVICE,
    TaskRuntimeScope,
    active_task_scope,
    current_task_scope,
)


@dataclass(frozen=True, slots=True, repr=False)
class ReviewedFillReadiness:
    _scope: TaskRuntimeScope = field(repr=False)
    _prepared: PreparedTextFill = field(repr=False)
    _store: Any = field(repr=False)
    _request_id: str = field(repr=False)

    def _active(self) -> bool:
        scope = self._scope
        target = self._prepared
        return bool(current_task_scope() is scope and active_task_scope(scope.session_id) is scope
                    and scope.services.get(REVIEWED_FILL_READINESS_SERVICE) is self
                    and scope.services.get(PREPARED_TEXT_FILL_SERVICE) is target
                    and target._is_retained()
                    and target._adapter.has_live_review_transport(target._page, target._observed_url))

    async def validate(self, *, session_id: str, step_id: str, capability: str,
                       adapter: Any | None = None, observed_url: str | None = None) -> bool:
        """Check exact binding again; does not consume, reserve or dispatch."""
        try:
            target = self._prepared
            if (capability != "web.fill" or session_id != self._scope.session_id
                    or step_id != target.step_id
                    or (adapter is not None and adapter is not target._adapter)
                    or (observed_url is not None and observed_url != target._observed_url)
                    or not self._active()):
                return False
            return (await target.ready(self._store, self._request_id, step_id=step_id,
                                       label=target._label, value=target._value)
                    and self._active())
        except Exception:  # noqa: BLE001
            return False

    async def validate_current(self) -> bool:
        """For independent gates assessing only the exact retained action."""
        return await self.validate(session_id=self._scope.session_id, step_id=self._prepared.step_id,
                                   capability="web.fill")

    async def boundary_context(self) -> dict[str, str] | None:
        """Only trusted identity and destination; no label, value or token."""
        if not await self.validate_current():
            return None
        return {"session_id": self._scope.session_id, "user_id": self._scope.user_id,
                "step_id": self._prepared.step_id, "capability": "web.fill",
                "observed_url": self._prepared._observed_url,
                "domain": self._prepared._context.domain}

    async def inspect_page_source(self) -> str | None:
        """For local captcha/risk checks; this must not be logged or emitted."""
        if not await self.validate_current():
            return None
        try:
            content = await self._prepared._page.content()
            # Refuse to silently truncate the security observation.
            if not isinstance(content, str) or len(content) > 2_000_000 or not await self.validate_current():
                return None
            return content
        except Exception:  # noqa: BLE001
            return None

    async def observed_risk_flags(self) -> tuple[str, ...] | None:
        if not await self.validate_current():
            return None
        flags = self._prepared._context.metadata.get("risk_flags", [])
        return tuple(str(item) for item in flags) if isinstance(flags, list) else ()

    async def inspect_restrictive_metadata(self) -> dict[str, Any] | None:
        """Captured context used only for additional vetoes, never authority."""
        from copy import deepcopy

        if not await self.validate_current():
            return None
        captured = self._prepared._context.metadata
        keys = ("user_preferences", "remaining_tool_calls", "remaining_steps", "remaining_time_seconds", "remaining_tokens",
                "remaining_cost_usd", "budget_exhausted", "risk_flags", "ambiguous_action",
                "irreversible_action", "captcha_detected", "captcha", "approved_domains",
                "domain_scope_source", "redirect_url", "final_url", "mcp_server", "mcp_id",
                "tool_origin", "external_tool", "adapter")
        return {key: deepcopy(captured[key]) for key in keys if key in captured}

    async def inspect_risk_parameters(self) -> dict[str, str] | None:
        """Worker-local risk assessment only; never events or generic params."""
        if not await self.validate_current():
            return None
        return {"selector": self._prepared._label, "value": self._prepared._value}


async def get_reviewed_fill_readiness(request_id: str, *, step_id: str) -> ReviewedFillReadiness | None:
    """Mint only from authoritative server state and the exact retained target."""
    scope = current_task_scope()
    if scope is None or active_task_scope(scope.session_id) is not scope or not request_id:
        return None
    try:
        prepared = scope.services.get(PREPARED_TEXT_FILL_SERVICE)
        if (type(prepared) is not PreparedTextFill or prepared.step_id != step_id
                or not prepared._is_retained()
                or not prepared._adapter.has_live_review_transport(prepared._page, prepared._observed_url)):
            return None
        # The state-store reference is obtained by the worker, never a request.
        store = await get_state_store()
        if not await prepared.ready(store, request_id, step_id=step_id,
                                   label=prepared._label, value=prepared._value):
            return None
        if (active_task_scope(scope.session_id) is not scope
                or scope.services.get(PREPARED_TEXT_FILL_SERVICE) is not prepared
                or not prepared._adapter.has_live_review_transport(prepared._page, prepared._observed_url)):
            return None
        existing = scope.services.get(REVIEWED_FILL_READINESS_SERVICE)
        if (type(existing) is ReviewedFillReadiness and existing._prepared is prepared
                and existing._request_id == request_id and existing._store is store):
            return existing if await existing.validate_current() else None
        proof = ReviewedFillReadiness(scope, prepared, store, request_id)
        scope.services[REVIEWED_FILL_READINESS_SERVICE] = proof
        return proof if await proof.validate_current() else None
    except Exception:  # noqa: BLE001
        return None
