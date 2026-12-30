"""Prepare one exact, visible text-field target without performing a browser action.

This is an opt-in review primitive, not an enabled capability. It deliberately
never calls click, fill, type, select, or any transport operation. A future
trusted dispatcher must recheck the same target, all independent guards and
consume the durable one-use authorization immediately before acting. A page's
script may still mutate DOM or send requests; this is not network isolation.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from aria.core.hand.capability import Capability, ExecutionContext
from aria.core.hand.guards.scoped_action_approval import (
    get_scoped_action_approvals,
    matches_live_scoped_binding,
    revoke_scoped_binding,
)
from aria.core.hand.guards.scoped_text_fill_preview import (
    register_text_fill_preview,
    revoke_text_fill_preview,
)
from aria.core.hand.guards.ssrf_guard import SSRFGuard
from aria.core.task_scope import (
    PREPARED_TEXT_FILL_SERVICE,
    REVIEWED_FILL_READINESS_SERVICE,
    TaskRuntimeScope,
    active_task_scope,
    current_task_scope,
)

# Restrict the initial preview to ordinary text/search inputs and textareas.
# No password, hidden, file, payment, one-time code or contenteditable controls.
_SNAPSHOT = r"""element => {
    if (!element.isConnected || element.ownerDocument !== document) return null;
    const tag = element.tagName.toLowerCase();
    const type = (element.type || '').toLowerCase();
    if (!(tag === 'textarea' || (tag === 'input' && ['text', 'search'].includes(type)))) return null;
    if (element.disabled || element.readOnly || element.matches(':disabled') || element.closest('[inert]')) return null;
    const labelText = Array.from(element.labels || []).map(x => (x.innerText || '').trim());
    const attributed = [element.id, element.name, element.getAttribute('aria-label'),
                        element.getAttribute('placeholder'), element.getAttribute('autocomplete'), ...labelText];
    const normalized = attributed.filter(Boolean).join(' ').toLowerCase();
    if (/(password|passcode|secret|one[-_ ]?time|otp|credential|card[-_ ]?(number|security|cvv)|credit[-_ ]?card|debit[-_ ]?card|payment|security[-_ ]?code|bank[-_ ]?account|cc[-_]|cvc|cvv|pin\b|رمز|گذرواژه|کارت بانکی|شماره کارت|کد تأیید|کد تایید|کد امنیتی|شماره حساب|شبا)/i.test(normalized)) return null;
    const form = element.form;
    return {tag, type, id: element.id || '', name: element.name || '',
            aria_label: element.getAttribute('aria-label') || '', labels: labelText,
            placeholder: element.getAttribute('placeholder') || '',
            autocomplete: element.getAttribute('autocomplete') || '',
            form_action: form ? form.action : '', form_method: form ? form.method : '',
            form_target: form ? form.target : '', value: element.value};
}"""


def _hash(snapshot: Any) -> str:
    data = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _eligible_url(url: str) -> bool:
    return url.startswith(("https://", "http://")) and bool(SSRFGuard.evaluate(url).allowed)


def _same_origin(left: str, right: str) -> bool:
    try:
        a, b = urlsplit(left), urlsplit(right)
        default = {"http": 80, "https": 443}
        return (a.scheme, a.hostname, a.port or default.get(a.scheme)) == (b.scheme, b.hostname, b.port or default.get(b.scheme))
    except (TypeError, ValueError):
        return False


async def _snapshot(element: Any, url: str) -> dict[str, Any] | None:
    if not await element.is_visible() or not await element.is_editable() or not await element.is_enabled():
        return None
    snapshot = await element.evaluate(_SNAPSHOT)
    if not isinstance(snapshot, dict):
        return None
    action = snapshot.get("form_action")
    if action and (not isinstance(action, str) or not _eligible_url(action) or not _same_origin(url, action)):
        return None
    if snapshot.get("form_target") not in {"", "_self"}:
        return None
    return snapshot


@dataclass(frozen=True, slots=True, repr=False)
class PreparedTextFill:
    """Server-only retained target; never populate this object from model metadata."""

    _scope: TaskRuntimeScope = field(repr=False)
    _adapter: Any = field(repr=False)
    _page: Any = field(repr=False)
    _element: Any = field(repr=False)
    _document: Any = field(repr=False)
    _context: ExecutionContext = field(repr=False)
    step_id: str
    _observed_url: str = field(repr=False)
    _label: str = field(repr=False)
    _value: str = field(repr=False)
    _target_id: str = field(repr=False)
    _snapshot_sha256: str = field(repr=False)
    _challenge_binding: dict[str, str] | None = field(default=None, init=False, repr=False)
    _closed: bool = field(default=False, init=False, repr=False)

    def _active(self) -> bool:
        return (not self._closed and current_task_scope() is self._scope and active_task_scope(self._scope.session_id) is self._scope
                and self._adapter.page is self._page)

    def _binding_parameters(self) -> dict[str, str]:
        return {"selector": self._label, "value": self._value,
                "review_target_id": self._target_id, "review_target_sha256": self._snapshot_sha256}

    async def still_matches(self, *, step_id: str, label: str, value: str) -> bool:
        """Re-observe the same DOM node, not merely a fresh matching selector."""
        if not self._active() or (step_id, label, value) != (self.step_id, self._label, self._value):
            return False
        candidate = None
        try:
            if self._page.is_closed() or self._page.url != self._observed_url:
                return False
            if self._adapter._destination_policy_failure(self._observed_url, Capability.WEB_FILL, self._context) is not None:
                return False
            locator = self._page.get_by_label(self._label, exact=True)
            if await locator.count() != 1:
                return False
            candidate = await locator.element_handle(timeout=1500)
            if candidate is None or not await self._element.evaluate("(element, other) => element === other", candidate):
                return False
            if not await self._element.evaluate("(element, doc) => element.ownerDocument === doc && element.isConnected", self._document):
                return False
            snapshot = await _snapshot(self._element, self._observed_url)
            return bool(snapshot is not None and _hash(snapshot) == self._snapshot_sha256
                        and self._active() and self._page.url == self._observed_url
                        and self._adapter._destination_policy_failure(self._observed_url, Capability.WEB_FILL, self._context) is None)
        except Exception:  # noqa: BLE001
            return False
        finally:
            if candidate is not None:
                try:
                    await candidate.dispose()
                except Exception:  # noqa: BLE001
                    pass

    async def issue(self) -> dict[str, Any]:
        """Retain exactly one reviewed target in the owning worker."""
        if not self._active():
            raise RuntimeError("review_scope_invalid")
        lock = self._scope.service("scoped_text_fill_lock", asyncio.Lock)
        async with lock:
            if not await self.still_matches(step_id=self.step_id, label=self._label, value=self._value):
                raise RuntimeError("reviewed_target_changed")
            if self._challenge_binding is not None:
                raise RuntimeError("review_target_already_issued")
            previous = self._scope.services.get(PREPARED_TEXT_FILL_SERVICE)
            if isinstance(previous, PreparedTextFill):
                await previous._close_locked()
            if not self._active():
                raise RuntimeError("review_scope_invalid")
            challenge = await get_scoped_action_approvals().issue(
                step_id=self.step_id, capability="web.fill", observed_url=self._observed_url,
                parameters=self._binding_parameters(), review_preview_id=self._target_id,
            )
            object.__setattr__(self, "_challenge_binding", dict(challenge["scoped_action_binding"]))
            self._scope.services[PREPARED_TEXT_FILL_SERVICE] = self
            try:
                register_text_fill_preview(self._scope, challenge, {"url": self._observed_url, "field": self._label, "value": self._value})
            except BaseException:
                await self._close_locked()
                raise
            return challenge

    def _is_retained(self) -> bool:
        return bool(self._active() and self._scope.services.get(PREPARED_TEXT_FILL_SERVICE) is self
                    and self._challenge_binding is not None
                    and matches_live_scoped_binding(self._scope, self._challenge_binding))

    async def ready(self, store: Any, request_id: str, *, step_id: str, label: str, value: str) -> bool:
        if not self._is_retained() or not await self.still_matches(step_id=step_id, label=label, value=value):
            return False
        return (await get_scoped_action_approvals().ready(
            store, request_id=request_id, step_id=self.step_id, capability="web.fill",
            observed_url=self._observed_url, parameters=self._binding_parameters(),
        ) and self._is_retained())

    async def private_preview(self) -> dict[str, str] | None:
        """Trusted owner-scope read only; never general events."""
        if self._challenge_binding is not None and not self._is_retained():
            return None
        if not await self.still_matches(step_id=self.step_id, label=self._label, value=self._value):
            return None
        return {"url": self._observed_url, "field": self._label, "value": self._value}

    async def close(self) -> None:
        if self._closed:
            return
        if current_task_scope() is not self._scope:
            raise RuntimeError("review_scope_invalid")
        lock = self._scope.services.get("scoped_text_fill_lock")
        if lock is None:
            await self._close_locked()
        else:
            async with lock:
                await self._close_locked()

    async def _close_locked(self) -> None:
        if self._closed:
            return
        object.__setattr__(self, "_closed", True)
        if self._scope.services.get(PREPARED_TEXT_FILL_SERVICE) is self:
            self._scope.services.pop(PREPARED_TEXT_FILL_SERVICE, None)
            self._scope.services.pop(REVIEWED_FILL_READINESS_SERVICE, None)
        revoke_text_fill_preview(self._scope, self._target_id)
        # Revocation above happens synchronously. Finish backend generation
        # invalidation and handle disposal even if the caller is cancelled.
        async def cleanup() -> None:
            try:
                if self._challenge_binding is not None:
                    await revoke_scoped_binding(self._scope, self._challenge_binding["binding_id"])
            finally:
                for handle in (self._element, self._document):
                    try:
                        await handle.dispose()
                    except Exception:  # noqa: BLE001
                        pass
                object.__setattr__(self, "_value", "")

        task = asyncio.create_task(cleanup())
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            await asyncio.shield(task)
            raise


async def get_ready_text_fill(store: Any, request_id: str, *, step_id: str, label: str, value: str) -> PreparedTextFill | None:
    """Return only the current server-owned exact target; does not consume."""
    scope = current_task_scope()
    if scope is None or active_task_scope(scope.session_id) is not scope:
        return None
    prepared = scope.services.get(PREPARED_TEXT_FILL_SERVICE)
    if isinstance(prepared, PreparedTextFill) and await prepared.ready(
        store, request_id, step_id=step_id, label=label, value=value,
    ):
        return prepared
    return None


async def prepare_text_fill(adapter: Any, *, context: ExecutionContext, label: str, value: str) -> PreparedTextFill:
    """Resolve one exact label in the current owned browser page, without mutation."""
    from aria.adapters.browser.adapter import BrowserAdapter  # noqa: PLC0415

    scope = current_task_scope()
    if (scope is None or active_task_scope(scope.session_id) is not scope
            or not isinstance(adapter, BrowserAdapter) or context.session_id != scope.session_id):
        raise RuntimeError("review_scope_invalid")
    context = context.model_copy(deep=True)
    step_id = context.step_id
    if (not isinstance(step_id, str) or not step_id.strip() or not isinstance(label, str)
            or not label or label != label.strip() or len(label) > 256 or not isinstance(value, str) or len(value) > 2000):
        raise ValueError("unsupported_text_fill_parameters")
    page = adapter.page
    if page is None or page.is_closed() or not _eligible_url(page.url):
        raise ValueError("unverified_review_page")
    observed_url = page.url
    if adapter._destination_policy_failure(observed_url, Capability.WEB_FILL, context) is not None:
        raise RuntimeError("review_destination_not_authorized")
    element = document = None
    try:
        locator = page.get_by_label(label, exact=True)
        if await locator.count() != 1:
            raise ValueError("review_target_not_unique")
        element = await locator.element_handle(timeout=1500)
        if element is None:
            raise ValueError("review_target_missing")
        document = await element.evaluate_handle("element => element.ownerDocument")
        snapshot = await _snapshot(element, observed_url)
        if snapshot is None:
            raise ValueError("unsupported_review_target")
        prepared = PreparedTextFill(scope, adapter, page, element, document, context, step_id, observed_url,
                                    label, value, str(uuid4()), _hash(snapshot))
        if not await prepared.still_matches(step_id=step_id, label=label, value=value):
            raise RuntimeError("reviewed_target_changed")
        return prepared
    except BaseException:
        for handle in (element, document):
            if handle is not None:
                try:
                    await handle.dispose()
                except Exception:  # noqa: BLE001
                    pass
        raise
