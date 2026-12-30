"""Browser automation adapter using Playwright."""

from __future__ import annotations

import asyncio
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import types
from collections import deque
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse, urlsplit

from playwright.async_api import Browser, Page, async_playwright

from aria.adapters.browser.form_filler import FormFiller
from aria.config import get_settings
from aria.core.events.baggage_policy import sanitize_subprocess_env
from aria.core.eye import get_eye
from aria.core.hand.capability import (
    Capability,
    CapabilityAdapter,
    CapabilityCategory,
    CapabilityResult,
    ExecutionContext,
)
from aria.core.hand.guards import RuntimeDomainGuard, SSRFGuard
from aria.core.hand.guards.scoped_proxy_lease import TaskScopedProxyLease
from aria.core.hand.safety_matrix import CapabilitySafetyMatrix
from aria.core.hand.uiref_resolver import get_uiref_resolver
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger
from aria.utils.net import extract_domains

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_VENDORED_BROWSER_USE_PACKAGE = _PROJECT_ROOT / "vendor" / "browser-use" / "browser_use"
_ADAPTIVE_LESSONS_PATH = _PROJECT_ROOT / "data" / "llm" / "feedback" / "web_agent_runtime_lessons.jsonl"
BROWSER_USE_AVAILABLE = bool(
    _VENDORED_BROWSER_USE_PACKAGE.exists() or importlib.util.find_spec("browser_use"),
)

try:
    from vendor.browser_use.aria_extensions import BrowserEventEmitter, HITLHooks
except ImportError:
    class BrowserEventEmitter:  # type: ignore[no-redef]
        """No-op fallback for optional browser-use event hooks."""

        async def on_navigation(self, _: str) -> None:
            return None

        async def on_click(self, _: str, __: Any = None) -> None:
            return None

        async def on_type(self, _: str, __: int = 0) -> None:
            return None

        async def on_action_failed(self, _: str, __: str) -> None:
            return None

    class HITLHooks:  # type: ignore[no-redef]
        """No-op fallback for optional browser-use HITL hooks."""

        async def on_request(self, *_: Any, **__: Any) -> None:
            return None

logger = get_logger(__name__)
_SEARCH_TOKENS = {
    "search",
    "find",
    "query",
    "lookup",
    "جستجو",
    "جست و جو",
    "جستوجو",
    "بگرد",
}
_DISMISS_TOKENS = {
    "close",
    "dismiss",
    "skip",
    "later",
    "not now",
    "no thanks",
    "cancel",
    "got it",
    "بستن",
    "رد",
    "بعدا",
    "فعلا نه",
    "انصراف",
}
_PERSIAN_CHARS_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
_TRACKING_URL_HINTS = (
    "utm_",
    "promo_",
    "campaign=",
    "clickid=",
    "intrack",
    "bcode=",
)
_LOW_VALUE_PATH_HINTS = (
    "/terms",
    "/privacy",
    "/about",
    "/contact",
    "/faq",
    "/help",
    "/support",
)
_AUTH_PATH_HINTS = (
    "/login",
    "/signin",
    "/signup",
    "/sso",
    "/openid-connect/",
    "/realms/",
)
_PRODUCT_INTENT_HINTS = (
    "product",
    "phone",
    "model",
    "price",
    "buy",
    "محصول",
    "گوشی",
    "موبایل",
    "مدل",
    "قیمت",
    "خرید",
)
_PRODUCT_IDENTIFIER_KEYWORDS = {
    "galaxy",
    "iphone",
    "xiaomi",
    "samsung",
    "redmi",
    "poco",
    "نوکیا",
    "سامسونگ",
    "شیائومی",
    "اپل",
}
_PRODUCT_QUERY_SIGNAL_TERMS = {
    "galaxy",
    "samsung",
    "iphone",
    "xiaomi",
    "redmi",
    "ultra",
    "pro",
    "plus",
    "سامسونگ",
    "گوشی",
    "موبایل",
    "ویتنام",
    "پک",
    "رم",
    "گیگابایت",
    "ظرفیت",
}
_CRITICAL_PRODUCT_TOKENS = {
    "ultra",
    "pro",
    "plus",
    "max",
    "note",
    "fold",
    "flip",
    "galaxy",
    "iphone",
    "samsung",
    "xiaomi",
    "سامسونگ",
    "شیائومی",
    "اپل",
}
_PRODUCT_IDENTIFIER_STOPWORDS = {
    "mobile",
    "phone",
    "smartphone",
    "model",
    "price",
    "product",
    "official",
    "global",
    "two",
    "dual",
    "sim",
    "capacity",
    "ram",
    "rom",
    "with",
    "and",
    "برای",
    "داخل",
    "قیمت",
    "گوشی",
    "موبایل",
    "مدل",
    "رم",
    "حافظه",
    "دو",
    "سیم",
    "کارت",
}
_CATEGORY_PATH_HINTS = (
    "/category/",
    "/search/category",
    "/search/?q=",
    "category-",
)
_AUTH_UI_TOKENS = {
    "login",
    "log in",
    "sign in",
    "signin",
    "signup",
    "ورود",
    "ثبت نام",
    "حساب کاربری",
}
_PRODUCT_MODEL_SIGNATURE_HINTS = {
    "ultra",
    "pro",
    "plus",
    "max",
    "note",
    "fold",
    "flip",
    "اولترا",
    "پرو",
    "پلاس",
    "مکس",
    "نوت",
}


class BrowserAdapter(CapabilityAdapter):
    """Browser automation adapter using Playwright."""

    def __init__(self, *, proxy_lease: TaskScopedProxyLease | None = None) -> None:
        """Initialize browser adapter; lease is a trusted internal opt-in only."""
        self._runtime_scope = current_task_scope()
        if proxy_lease is not None and (
            self._runtime_scope is None or not isinstance(proxy_lease, TaskScopedProxyLease)
            or not proxy_lease.usable_by_owner()
        ):
            raise RuntimeError("task_proxy_lease_unavailable")
        self._proxy_lease = proxy_lease
        self._playwright = None
        self._browser: Browser | None = None
        self._context = None
        self._page: Page | None = None
        self._eye = None
        self._form_filler: FormFiller | None = None
        self._playwright_install_attempted = False
        self._current_user_agent: str | None = None
        self._last_ua_rotation_tier: int | None = None
        self._user_agent_pool = [
            # Generic modern Chromium user agents (non-site-specific).
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
        ]
        self._user_agent_index = 0
        settings = get_settings()
        self._browser_use_settings = settings.vendor.browser_use
        # Hand is a deterministic execution boundary: no agent loops and no LLM orchestration.
        # Keep browser-use wiring present for backward compatibility, but disabled in runtime path.
        self._browser_use_enabled = False
        self._browser_event_emitter: BrowserEventEmitter | None = None
        self._browser_use_agent = None
        self._hitl_hooks: HITLHooks | None = None
        self._adaptive_lessons_path = _ADAPTIVE_LESSONS_PATH
        self._network_fallback_attempted = False
        self._runtime_domain_guard = RuntimeDomainGuard()
        self._redirect_chain: list[dict[str, Any]] = []
        self._max_redirect_chain = 12

        if self._browser_use_enabled:
            self._browser_event_emitter = BrowserEventEmitter()
            self._hitl_hooks = HITLHooks()
            self._safe_log_info("browser-use integration enabled")

    @property
    def category(self) -> CapabilityCategory:
        """Return capability category."""
        return CapabilityCategory.WEB

    @property
    def capabilities(self) -> list[Capability]:
        """Return list of supported capabilities."""
        return [
            Capability.WEB_NAVIGATE,
            Capability.WEB_AGENT,
            Capability.WEB_CLICK,
            Capability.WEB_FILL,
            Capability.WEB_SELECT,
            Capability.WEB_EXTRACT,
            Capability.WEB_SCREENSHOT,
            Capability.WEB_SCROLL,
            Capability.WEB_WAIT,
            Capability.WEB_UPLOAD,
        ]

    def _scope_matches(self, context: ExecutionContext | None = None) -> bool:
        scope = current_task_scope()
        if scope is not self._runtime_scope:
            return False
        return scope is None or (
            active_task_scope(scope.session_id) is scope
            and (context is None or context.session_id == scope.session_id)
            and (self._proxy_lease is None or self._proxy_lease.usable_by_owner())
        )

    def _scoped_execution_failure(self, capability: Capability, context: ExecutionContext) -> CapabilityResult | None:
        if not self._scope_matches(context):
            return CapabilityResult.fail(
                "Browser task runtime scope is invalid",
                data={"safety_decision": "block", "error_code": "task_scope_invalid"},
            )
        if CapabilitySafetyMatrix.requires_scoped_web_review(capability.value):
            return CapabilityResult.fail(
                "Scoped browser side effect requires verified action-bound human approval",
                data={"safety_decision": "require_human", "error_code": "HAND_SIDE_EFFECT_REQUIRES_HITL"},
            )
        return None

    def has_live_review_transport(self, page: Page, observed_url: str) -> bool:
        """Trusted opt-in transport check, not an OS isolation assertion."""
        lease = self._proxy_lease
        return bool(lease is not None and self._scope_matches()
                    and self._page is page and not page.is_closed()
                    and page.url == observed_url and lease.permits_browser_url(observed_url))

    async def get_current_url(self) -> str | None:
        """Return current browser URL as runtime source-of-truth."""
        if not self._scope_matches() or self._page is None:
            return None
        try:
            current = str(self._page.url or "").strip()
        except Exception:  # noqa: BLE001
            return None
        return current or None

    async def initialize(self) -> None:
        """Start browser and connect Eye."""
        if not self._scope_matches():
            raise RuntimeError("task_scope_invalid")
        settings = get_settings().hand.browser
        self._playwright = await async_playwright().start()
        self._browser = await self._launch_browser_with_fallback(
            headless=settings.headless,
            slow_mo=settings.slow_mo,
        )
        viewport = {"width": settings.viewport.width, "height": settings.viewport.height}
        self._context = await self._new_context(viewport=viewport)
        self._page = await self._context.new_page()
        self._page.set_default_timeout(settings.timeout)
        self._attach_navigation_watcher()

        self._eye = await get_eye()
        self._eye.set_browser_page(self._page)
        self._form_filler = FormFiller(self)

        self._safe_log_info("Browser adapter initialized", headless=settings.headless)

    def _is_page_closed(self) -> bool:
        if self._page is None:
            return True
        if not hasattr(self._page, "is_closed"):
            return False
        try:
            return bool(self._page.is_closed())
        except Exception:
            return True

    async def _new_context(self, *, viewport: dict[str, int]) -> Any:  # noqa: ANN401
        if self._browser is None:
            msg = "Browser not initialized"
            raise RuntimeError(msg)
        task_scoped = current_task_scope() is not None
        kwargs: dict[str, Any] = {"viewport": viewport}
        if self._current_user_agent:
            kwargs["user_agent"] = self._current_user_agent
        if task_scoped:
            kwargs["service_workers"] = "block"
        lease = self._proxy_lease
        if lease is not None:
            if not self._scope_matches():
                raise RuntimeError("task_proxy_lease_unavailable")
            # No credentials appear in metadata, logging, events or settings.
            kwargs["proxy"] = {**lease.browser_proxy_settings(), "bypass": "<-loopback>"}
        try:
            context = await self._browser.new_context(**kwargs)
        except Exception:
            if lease is not None:
                raise RuntimeError("task_proxy_context_failed") from None
            raise
        if lease is not None and not self._scope_matches():
            await self._close_unusable_scoped_context(context)
            raise RuntimeError("task_proxy_lease_unavailable")
        if not task_scoped:
            return context

        route = getattr(context, "route", None)
        route_web_socket = getattr(context, "route_web_socket", None)
        if not callable(route) or not callable(route_web_socket):
            await self._close_unusable_scoped_context(context)
            raise RuntimeError("task_browser_network_guard_unavailable")
        try:
            # Register before any caller can create a page in this context.
            await route("**/*", self._guard_leased_request if lease is not None else self._guard_scoped_request)
            await route_web_socket("**/*", self._block_scoped_websocket)
            if lease is not None and not self._scope_matches():
                raise RuntimeError("task_proxy_lease_unavailable")
        except Exception:
            await self._close_unusable_scoped_context(context)
            raise RuntimeError("task_browser_network_guard_unavailable") from None
        return context

    @staticmethod
    async def _close_unusable_scoped_context(context: Any) -> None:  # noqa: ANN401
        close = getattr(context, "close", None)
        if callable(close):
            try:
                await close()
            except Exception:  # noqa: BLE001
                pass

    @staticmethod
    async def _guard_scoped_request(route: Any, request: Any) -> None:  # noqa: ANN401
        """Apply the SSRF guard to each routed HTTP request in an API task."""
        try:
            request_url = str(getattr(request, "url", "") or "")
            if urlsplit(request_url).scheme.lower() not in {"http", "https"}:
                await route.abort("blockedbyclient")
                return
            decision = SSRFGuard.evaluate(request_url)
            if decision.allowed:
                await route.continue_()
                return
        except Exception:  # noqa: BLE001
            # Any parse or routing failure is denied below.
            pass
        try:
            await route.abort("blockedbyclient")
        except Exception:  # noqa: BLE001
            pass

    async def _guard_leased_request(self, route: Any, request: Any) -> None:  # noqa: ANN401
        """Allow only live lease HTTPS hosts, with no direct HTTP fallback."""
        lease = self._proxy_lease
        try:
            if lease is not None and lease.permits_browser_url(str(getattr(request, "url", "") or "")):
                await route.continue_()
                return
        except Exception:  # noqa: BLE001
            pass
        try:
            await route.abort("blockedbyclient")
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    async def _block_scoped_websocket(websocket_route: Any) -> None:  # noqa: ANN401
        """Close scoped WebSocket routes without connecting them upstream."""
        try:
            await websocket_route.close(code=1008, reason="task_scope_websocket_blocked")
        except Exception:  # noqa: BLE001
            # Never call connect_to_server: an interception failure cannot
            # turn into an upstream WebSocket connection.
            pass

    async def _ensure_page_ready(self) -> bool:
        if not self._scope_matches():
            return False
        if not self._is_page_closed():
            return True
        if self._browser is None:
            return False
        settings = get_settings().hand.browser
        viewport = {"width": settings.viewport.width, "height": settings.viewport.height}
        if self._context is None:
            self._context = await self._new_context(viewport=viewport)
        try:
            self._page = await self._context.new_page()
        except Exception:  # noqa: BLE001
            self._context = await self._new_context(viewport=viewport)
            self._page = await self._context.new_page()
        self._page.set_default_timeout(settings.timeout)
        self._attach_navigation_watcher()
        if self._eye is not None:
            self._eye.set_browser_page(self._page)
        return True

    async def _relaunch_browser_and_page(self, *, prefer_system: bool, reason: str) -> bool:
        """Relaunch the browser instance and recreate context/page.

        Used for resilience against enterprise networking/proxy issues where a
        launched browser can exist but cannot reach the network.
        """
        if self._playwright is None:
            return False

        settings = get_settings().hand.browser
        viewport = {"width": settings.viewport.width, "height": settings.viewport.height}

        try:
            if self._page is not None:
                await self._page.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close page during relaunch", error=str(exc))
        try:
            if self._context is not None:
                await self._context.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close context during relaunch", error=str(exc))
        try:
            if self._browser is not None:
                await self._browser.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close browser during relaunch", error=str(exc))

        try:
            self._browser = await self._launch_browser_with_fallback(
                headless=settings.headless,
                slow_mo=settings.slow_mo,
                prefer_system=prefer_system,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Browser relaunch failed", reason=reason, error=str(exc))
            return False

        self._context = await self._new_context(viewport=viewport)
        self._page = await self._context.new_page()
        self._page.set_default_timeout(settings.timeout)
        self._attach_navigation_watcher()
        if self._eye is not None:
            self._eye.set_browser_page(self._page)
            screenshot_service = getattr(self._eye, "screenshot_service", None)
            if screenshot_service is not None and hasattr(screenshot_service, "set_browser_page"):
                try:
                    screenshot_service.set_browser_page(self._page)
                except Exception:  # noqa: BLE001
                    pass
        return True

    def _next_user_agent(self) -> str | None:
        if not self._user_agent_pool:
            return None
        self._user_agent_index = (self._user_agent_index + 1) % len(self._user_agent_pool)
        ua = str(self._user_agent_pool[self._user_agent_index] or "").strip()
        return ua or None

    async def _rotate_user_agent(self, *, tier: int) -> str | None:
        """Rotate the browser user-agent at most once per backoff tier."""
        if self._browser is None:
            return None
        if self._last_ua_rotation_tier == int(tier):
            return None
        ua = self._next_user_agent()
        if not ua:
            return None
        self._current_user_agent = ua
        self._last_ua_rotation_tier = int(tier)

        settings = get_settings().hand.browser
        viewport = {"width": settings.viewport.width, "height": settings.viewport.height}

        try:
            if self._page is not None:
                await self._page.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close page during UA rotation", error=str(exc))
        try:
            if self._context is not None:
                await self._context.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close context during UA rotation", error=str(exc))

        self._context = await self._new_context(viewport=viewport)
        self._page = await self._context.new_page()
        self._page.set_default_timeout(settings.timeout)
        self._attach_navigation_watcher()
        if self._eye is not None:
            self._eye.set_browser_page(self._page)
            screenshot_service = getattr(self._eye, "screenshot_service", None)
            if screenshot_service is not None and hasattr(screenshot_service, "set_browser_page"):
                try:
                    screenshot_service.set_browser_page(self._page)
                except Exception:  # noqa: BLE001
                    pass
        return ua

    def _attach_navigation_watcher(self) -> None:
        """Track post-action URL changes for source-of-truth redirect evidence."""
        if self._page is None:
            return
        try:
            if hasattr(self._page, "on"):
                self._page.on(
                    "framenavigated",
                    lambda frame: self._record_navigation(str(getattr(frame, "url", "") or "")),
                )
            self._record_navigation(str(self._page.url or ""))
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to attach browser navigation watcher", error=str(exc))

    def _record_navigation(self, url: str) -> None:
        normalized = str(url or "").strip()
        if not normalized:
            return
        if self._redirect_chain and self._redirect_chain[-1].get("url") == normalized:
            return
        self._redirect_chain.append({"url": normalized, "at": time.time()})
        if len(self._redirect_chain) > self._max_redirect_chain:
            self._redirect_chain = self._redirect_chain[-self._max_redirect_chain :]

    def _recent_redirect_chain(self) -> list[str]:
        return [str(item.get("url") or "") for item in self._redirect_chain if str(item.get("url") or "")]

    async def _launch_browser_with_fallback(
        self,
        *,
        headless: bool,
        slow_mo: int,
        prefer_system: bool = False,
    ) -> Browser:
        """Launch Playwright Chromium with resilient fallbacks.

        Order:
        1) bundled chromium
        2) Playwright channel=chrome
        3) Playwright channel=msedge
        4) executable_path (Chrome first, then Edge)
        5) if Playwright browsers are missing: attempt `playwright install chromium` once, then retry (1)
        """
        if self._playwright is None:
            msg = "Playwright is not initialized"
            raise RuntimeError(msg)

        if self._proxy_lease is not None:
            if not self._scope_matches() or prefer_system:
                raise RuntimeError("task_proxy_lease_unavailable")
            # Never silently relaunch a leased browser unproxied, install a
            # browser on demand, or switch to a system browser. Chromium
            # flags reduce alternative traffic paths but are not an OS sandbox.
            try:
                opts = {**self._proxy_lease.browser_proxy_settings(), "bypass": "<-loopback>"}
                return await self._playwright.chromium.launch(
                    headless=headless, slow_mo=slow_mo, proxy=opts,
                    args=["--disable-background-networking", "--disable-quic",
                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
                )
            except Exception:
                raise RuntimeError("task_proxy_browser_launch_failed") from None

        failures: list[dict[str, Any]] = []

        def looks_like_missing_browsers(error: str) -> bool:
            hay = (error or "").lower()
            return (
                "playwright install" in hay
                or "executable doesn't exist" in hay
                or "browser has been closed" in hay
                or "chromium_headless_shell" in hay
            )

        async def emit_launch_failure(
            *,
            reason: str,
            chosen_fallback: str,
            final_executable_path: str | None,
            next_action: str,
        ) -> None:
            try:
                await EventEmitter.emit(
                    EventType.AGENT_ERROR,
                    {
                        "severity": "error",
                        "code": "browser_launch_failure",
                        "message": "Browser launch required fallback",
                        "context": {
                            "reason": reason,
                            "chosen_fallback": chosen_fallback,
                            "final_executable_path": final_executable_path,
                            "next_action": next_action,
                        },
                    },
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Launch failure event skipped", error=str(exc))

        async def try_launch(label: str, *, final_path: str | None = None, **kwargs: Any) -> Browser | None:
            try:
                return await self._playwright.chromium.launch(
                    headless=headless,
                    slow_mo=slow_mo,
                    **kwargs,
                )
            except Exception as exc:  # noqa: BLE001
                failures.append({"label": label, "error": self._safe_log_error(exc), "final_path": final_path})
                return None

        async def launch_bundled_with_install() -> Browser | None:
            bundled = await try_launch("bundled_chromium")
            if bundled is not None:
                return bundled

            # If this looks like Playwright browsers are missing, try installing Chromium once.
            if (
                failures
                and looks_like_missing_browsers(str(failures[-1].get("error") or ""))
                and not self._playwright_install_attempted
            ):
                self._playwright_install_attempted = True
                try:
                    result = await asyncio.to_thread(
                        subprocess.run,
                        [sys.executable, "-m", "playwright", "install", "chromium"],
                        capture_output=True,
                        text=True,
                        check=False,
                        env=sanitize_subprocess_env(),
                    )
                    if int(result.returncode) == 0:
                        installed = await try_launch("bundled_chromium_after_install")
                        if installed is not None:
                            await emit_launch_failure(
                                reason=str(failures[-1].get("error") or ""),
                                chosen_fallback="playwright_install_chromium",
                                final_executable_path=None,
                                next_action="proceed",
                            )
                            return installed
                except Exception as exc:  # noqa: BLE001
                    failures.append(
                        {"label": "playwright_install_failed", "error": self._safe_log_error(exc), "final_path": None},
                    )
            return None

        # Some enterprise environments require the system browser channel (proxy/policies).
        # Allow a "prefer system" mode (used after navigation-level network failures).
        if prefer_system:
            chrome_channel = await try_launch("channel_chrome", channel="chrome")
            if chrome_channel is not None:
                await emit_launch_failure(
                    reason=str(failures[0].get("error") if failures else ""),
                    chosen_fallback="channel=chrome",
                    final_executable_path=None,
                    next_action="proceed",
                )
                return chrome_channel

            edge_channel = await try_launch("channel_msedge", channel="msedge")
            if edge_channel is not None:
                await emit_launch_failure(
                    reason=str(failures[0].get("error") if failures else ""),
                    chosen_fallback="channel=msedge",
                    final_executable_path=None,
                    next_action="proceed",
                )
                return edge_channel

            for name, path in self._system_browser_executables():
                if not path.exists():
                    continue
                launched = await try_launch(
                    f"executable_path_{name}",
                    executable_path=str(path),
                    final_path=str(path),
                )
                if launched is not None:
                    await emit_launch_failure(
                        reason=str(failures[0].get("error") if failures else ""),
                        chosen_fallback=f"executable_path:{name}",
                        final_executable_path=str(path),
                        next_action="proceed",
                    )
                    return launched

            bundled = await launch_bundled_with_install()
            if bundled is not None:
                await emit_launch_failure(
                    reason=str(failures[0].get("error") if failures else ""),
                    chosen_fallback="bundled_chromium",
                    final_executable_path=None,
                    next_action="proceed",
                )
                return bundled

        if not prefer_system:
            primary = await launch_bundled_with_install()
            if primary is not None:
                return primary

            chrome_channel = await try_launch("channel_chrome", channel="chrome")
            if chrome_channel is not None:
                await emit_launch_failure(
                    reason=str(failures[0].get("error") if failures else ""),
                    chosen_fallback="channel=chrome",
                    final_executable_path=None,
                    next_action="proceed",
                )
                return chrome_channel

            edge_channel = await try_launch("channel_msedge", channel="msedge")
            if edge_channel is not None:
                await emit_launch_failure(
                    reason=str(failures[0].get("error") if failures else ""),
                    chosen_fallback="channel=msedge",
                    final_executable_path=None,
                    next_action="proceed",
                )
                return edge_channel

            # Final fallback: system browser executable paths (Chrome first, then Edge).
            for name, path in self._system_browser_executables():
                if not path.exists():
                    continue
                launched = await try_launch(
                    f"executable_path_{name}",
                    executable_path=str(path),
                    final_path=str(path),
                )
                if launched is not None:
                    await emit_launch_failure(
                        reason=str(failures[0].get("error") if failures else ""),
                        chosen_fallback=f"executable_path:{name}",
                        final_executable_path=str(path),
                        next_action="proceed",
                    )
                    return launched

        # Nothing worked.
        reason = str(failures[-1].get("error") if failures else "unknown")
        await emit_launch_failure(
            reason=reason,
            chosen_fallback=str(failures[-1].get("label") if failures else "unknown"),
            final_executable_path=str(failures[-1].get("final_path") or "") or None,
            next_action="check_playwright_install_or_system_browser",
        )
        raise RuntimeError(f"browser_launch_failed:{reason}")

    @staticmethod
    def _system_browser_executables() -> list[tuple[str, Path]]:
        """Return candidate system browser executables (Chrome first, then Edge)."""
        candidates: list[tuple[str, Path]] = []
        if sys.platform.startswith("win"):
            program_files = Path(os.getenv("ProgramFiles", "C:\\Program Files"))
            program_files_x86 = Path(os.getenv("ProgramFiles(x86)", "C:\\Program Files (x86)"))
            local_app_data = Path(os.getenv("LOCALAPPDATA", ""))

            candidates.extend(
                [
                    ("chrome", program_files / "Google" / "Chrome" / "Application" / "chrome.exe"),
                    ("chrome", program_files_x86 / "Google" / "Chrome" / "Application" / "chrome.exe"),
                    ("chrome", local_app_data / "Google" / "Chrome" / "Application" / "chrome.exe"),
                    ("msedge", program_files / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                    ("msedge", program_files_x86 / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                ],
            )
        elif sys.platform == "darwin":
            candidates.extend(
                [
                    ("chrome", Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")),
                    ("msedge", Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")),
                ],
            )
        else:
            candidates.extend(
                [
                    ("chrome", Path("/usr/bin/google-chrome")),
                    ("chrome", Path("/usr/bin/chromium-browser")),
                    ("chrome", Path("/usr/bin/chromium")),
                    ("msedge", Path("/usr/bin/microsoft-edge")),
                ],
            )

        # De-dup while preserving order.
        seen: set[str] = set()
        out: list[tuple[str, Path]] = []
        for name, path in candidates:
            key = f"{name}:{path}"
            if key in seen:
                continue
            seen.add(key)
            out.append((name, path))
        return out

    @staticmethod
    async def _page_goto_compat(
        page: Any,
        url: str,
        *,
        wait_until: str,
        timeout_ms: int | None = None,
    ) -> Any:
        """Navigate with a targeted compatibility fallback for lightweight page doubles."""
        kwargs: dict[str, Any] = {"wait_until": wait_until}
        if timeout_ms is not None:
            kwargs["timeout"] = timeout_ms
        try:
            return await page.goto(url, **kwargs)
        except TypeError as exc:
            if timeout_ms is None or "unexpected keyword argument 'timeout'" not in str(exc):
                raise
            return await page.goto(url, wait_until=wait_until)

    @staticmethod
    def _safe_log_error(exc: Exception) -> str:
        """Return an ASCII-safe exception summary for console loggers."""
        message = str(exc).strip().splitlines()[0] if str(exc).strip() else exc.__class__.__name__
        return message.encode("ascii", "replace").decode("ascii")

    @staticmethod
    def _safe_log_info(event: str, **kwargs: Any) -> None:
        try:
            logger.info(event, **kwargs)
        except OSError:
            return
        except Exception:
            return

    @staticmethod
    def _safe_log_exception(event: str, **kwargs: Any) -> None:
        try:
            logger.exception(event, **kwargs)
        except OSError:
            return
        except Exception:
            return

    async def cleanup(self) -> None:
        """Close browser resources."""
        if self._page:
            await self._page.close()
        if self._context is not None:
            try:
                await self._context.close()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to close browser context", error=str(exc))
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        if isinstance(self._browser_use_agent, dict):
            browser_session = self._browser_use_agent.get("browser_session")
            if browser_session is not None and hasattr(browser_session, "close"):
                try:
                    close_result = browser_session.close()
                    if asyncio.iscoroutine(close_result):
                        await close_result
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to close browser-use session", error=str(exc))
        self._safe_log_info("Browser adapter cleaned up")

    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Execute browser capability."""
        blocked = self._scoped_execution_failure(capability, context)
        if blocked is not None:
            return blocked
        start_time = time.time()
        await self._emit_event(
            EventType.HAND_EXECUTION_STARTED,
            capability,
            {"parameters_redacted": True} if self._runtime_scope is not None else {"parameters": parameters},
            context,
        )

        try:
            await self._ensure_page_ready()
            if self._eye is not None and self._page is not None:
                screenshot_service = getattr(self._eye, "screenshot_service", None)
                if screenshot_service is not None and hasattr(screenshot_service, "set_browser_page"):
                    try:
                        screenshot_service.set_browser_page(self._page)
                    except Exception:  # noqa: BLE001
                        pass
            result = await self._execute_capability(capability, parameters, context)
            result = await self._post_action_runtime_guard(
                capability=capability,
                result=result,
                context=context,
            )
            if capability.value.startswith("web.") and (result.success or self._runtime_scope is None):
                payload = dict(result.data) if isinstance(result.data, dict) else {}
                payload["redirect_chain"] = self._recent_redirect_chain()
                result.data = payload

            result.duration_ms = int((time.time() - start_time) * 1000)
            payload = {"success": result.success, "duration_ms": result.duration_ms}
            await self._emit_event(
                EventType.HAND_EXECUTION_COMPLETED,
                capability,
                payload,
                context,
            )
            return result
        except Exception as exc:
            self._safe_log_exception("Browser execution failed", capability=capability.value)
            duration_ms = int((time.time() - start_time) * 1000)
            error_message = type(exc).__name__ if self._runtime_scope is not None else str(exc)
            await self._emit_event(
                EventType.HAND_EXECUTION_FAILED,
                capability,
                {"error": error_message, "duration_ms": duration_ms},
                context,
            )
            return CapabilityResult.fail(error_message, duration_ms=duration_ms)

    def _destination_policy_failure(
        self, url: str, capability: Capability, context: ExecutionContext,
    ) -> CapabilityResult | None:
        """Check explicit destinations and observable links before navigation.

        This is a pre-action check, not a network sandbox: redirects, scripts,
        coordinates and subresources still require independent egress controls.
        """
        metadata = dict(context.metadata or {})
        approved_domains = metadata.get("approved_domains")
        if "approved_domains" in metadata and (
            metadata.get("domain_scope_source") != "user_goal"
            or not isinstance(approved_domains, list)
            or not approved_domains
            or not all(isinstance(item, str) and item.strip() for item in approved_domains)
        ):
            return CapabilityResult.fail(
                "Missing trusted session domain scope",
                data={"safety_decision": "require_human", "error_code": "runtime_domain_requires_human"},
            )
        decision = self._runtime_domain_guard.evaluate(
            url=url,
            capability=capability.value,
            domain_context=str(metadata.get("goal_domain") or context.domain or "job_apply"),
            approved_domains=approved_domains if isinstance(approved_domains, list) else [],
            session_id=context.session_id,
            step_id=context.step_id,
        )
        if decision.allowed:
            return None
        return CapabilityResult.fail(
            decision.reason or "runtime_domain_violation",
            data={
                "status": "blocked",
                "safety_decision": "require_human" if decision.require_human else "block",
                "error_code": decision.error_code,
                "reason": decision.reason,
                "hitl_request": decision.hitl_request,
                "current_url": str(getattr(self._page, "url", "") or ""),
            },
        )

    async def _post_action_runtime_guard(
        self,
        *,
        capability: Capability,
        result: CapabilityResult,
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Apply source-of-truth runtime URL guards after actions that may navigate."""
        if not capability.value.startswith("web."):
            return result
        current_url = await self.get_current_url()
        payload = dict(result.data) if isinstance(result.data, dict) else {}
        if current_url:
            payload["current_url"] = current_url
        scoped = self._runtime_scope is not None
        if not scoped and capability not in {
            Capability.WEB_NAVIGATE,
            Capability.WEB_CLICK,
            Capability.WEB_SELECT,
            Capability.WEB_UPLOAD,
        }:
            result.data = payload
            return result

        if not current_url or (scoped and not self._scope_matches(context)):
            if scoped:
                return CapabilityResult.fail(
                    "Browser destination is unverified",
                    data={"safety_decision": "block", "error_code": "runtime_destination_unverified",
                          "effect_unknown": bool(result.success and capability in {Capability.WEB_NAVIGATE, Capability.WEB_SCROLL})},
                )
            result.data = payload
            return result

        blocked = self._destination_policy_failure(current_url, capability, context)
        if blocked is not None:
            # Never return a page's extracted content after losing destination
            # authorization; a read can race a script-triggered navigation.
            blocked.data = dict(blocked.data or {}) if scoped else {**payload, **(blocked.data or {})}
            if result.success and (not scoped or capability in {Capability.WEB_NAVIGATE, Capability.WEB_SCROLL}):
                blocked.data["effect_unknown"] = True
                blocked.data["safety_decision"] = "block"
            return blocked
        result.data = payload
        return result

    async def execute_natural_language(
        self,
        instruction: str,
        context: ExecutionContext | dict[str, Any] | None = None,
    ) -> CapabilityResult:
        """Disable agentic browser execution from Hand boundary."""
        _ = instruction, context
        return CapabilityResult.fail(
            "browser_agent_loop_disabled",
            data={
                "safety_decision": "require_human",
                "error_code": "browser_agent_loop_disabled",
                "reason": "Hand does not execute agentic/browser-use loops. Use explicit capability calls only.",
            },
        )

    async def _execute_capability(  # noqa: C901, PLR0911
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Execute a browser capability."""
        blocked = self._scoped_execution_failure(capability, context)
        if blocked is not None:
            return blocked
        if capability == Capability.WEB_AGENT:
            return await self._agent(parameters, context)

        if self._page is None:
            return CapabilityResult.fail("Browser page not initialized")

        if self._runtime_scope is not None and capability != Capability.WEB_NAVIGATE:
            # Direct adapter callers must not read/scroll an unauthorized page
            # before the post-action policy gets a chance to inspect it.
            observed_url = await self.get_current_url()
            if not observed_url or not self._scope_matches(context):
                return CapabilityResult.fail(
                    "Browser destination is unverified",
                    data={"safety_decision": "block", "error_code": "runtime_destination_unverified"},
                )
            blocked = self._destination_policy_failure(observed_url, capability, context)
            if blocked is not None:
                return blocked

        if capability == Capability.WEB_NAVIGATE:
            target = str(parameters.get("url") or "").strip()
            if target == "about:blank" or not target:
                return CapabilityResult.fail("HTTP(S) URL required")
            blocked = self._destination_policy_failure(target, capability, context)
            if blocked is not None:
                return blocked
            return await self._navigate(parameters, context)
        if capability == Capability.WEB_CLICK:
            return await self._click(parameters, context)
        if capability == Capability.WEB_FILL:
            return await self._fill(parameters)
        if capability == Capability.WEB_SELECT:
            return await self._select(parameters)
        if capability == Capability.WEB_EXTRACT:
            return await self._extract(parameters)
        if capability == Capability.WEB_SCREENSHOT:
            return await self._screenshot(parameters)
        if capability == Capability.WEB_SCROLL:
            return await self._scroll(parameters)
        if capability == Capability.WEB_WAIT:
            return await self._wait(parameters)
        if capability == Capability.WEB_UPLOAD:
            return await self._upload(parameters)

        return CapabilityResult.fail(f"Unknown capability: {capability}")

    async def _init_browser_use_agent(self) -> None:
        """Keep compatibility hook but disable browser-use in Hand runtime."""
        if self._browser_use_agent is None:
            self._browser_use_agent = {"mode": "disabled"}

    def _browser_use_profile_dir(self) -> Path:
        """Return persistent profile dir for browser-use sessions."""
        configured = str(getattr(self._browser_use_settings, "user_data_dir", "") or "").strip()
        profile_dir = Path(configured).expanduser() if configured else (_PROJECT_ROOT / "data" / "browser_use" / "profile")
        profile_dir.mkdir(parents=True, exist_ok=True)
        return profile_dir

    def _resolve_browser_use_binary(self) -> str | None:
        """Resolve a local Chromium-based browser executable for browser-use."""
        configured_path = str(getattr(self._browser_use_settings, "executable_path", "") or "").strip()
        env_path = str(os.getenv("BROWSER_USE_EXECUTABLE_PATH", "") or "").strip()
        candidates: list[Path] = []

        for raw in (configured_path, env_path):
            if raw:
                candidates.append(Path(raw).expanduser())

        if sys.platform.startswith("win"):
            local_app_data = Path(os.getenv("LOCALAPPDATA", "")).expanduser()
            program_files = Path(os.getenv("ProgramFiles", r"C:\Program Files"))
            program_files_x86 = Path(os.getenv("ProgramFiles(x86)", r"C:\Program Files (x86)"))
            candidates.extend(
                [
                    program_files / "Google" / "Chrome" / "Application" / "chrome.exe",
                    program_files_x86 / "Google" / "Chrome" / "Application" / "chrome.exe",
                    local_app_data / "Google" / "Chrome" / "Application" / "chrome.exe",
                    program_files / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                    program_files_x86 / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                    local_app_data / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                ],
            )

        for candidate in candidates:
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if resolved.exists() and resolved.is_file():
                return str(resolved)
        return None

    @staticmethod
    def _prepare_browser_use_package(vendor_browser_use: Path) -> None:
        """Register browser_use package lazily without importing optional providers."""
        if "browser_use" in sys.modules:
            return
        package_root = vendor_browser_use / "browser_use"
        if not package_root.exists():
            return
        module = types.ModuleType("browser_use")
        module.__file__ = str(package_root / "__init__.py")
        module.__package__ = "browser_use"
        module.__path__ = [str(package_root)]  # type: ignore[attr-defined]
        spec = importlib.machinery.ModuleSpec(
            name="browser_use",
            loader=None,
            is_package=True,
        )
        spec.submodule_search_locations = [str(package_root)]
        module.__spec__ = spec
        sys.modules["browser_use"] = module

    async def _execute_with_browser_use(
        self,
        instruction: str,
        context: ExecutionContext,
    ) -> dict[str, Any]:
        """Agentic browser loops are disabled at Hand boundary."""
        _ = instruction, context
        return {
            "action_type": "agent_disabled",
            "success": False,
            "error": "browser_agent_loop_disabled",
        }

    @staticmethod
    def _should_skip_native_browser_use(instruction: str) -> bool:
        lowered = str(instruction or "").lower()
        if not lowered:
            return False
        has_schema_markers = (
            "return json only" in lowered
            or "\"offers\"" in lowered
            or "{\"" in lowered
        )
        needs_exact_extraction = (
            "collect all visible" in lowered
            or "extract" in lowered
            or "same product" in lowered
        )
        return has_schema_markers and needs_exact_extraction

    def _is_native_result_usable(self, instruction: str, result: Any) -> bool:  # noqa: ANN401
        if not self._should_skip_native_browser_use(instruction):
            return True
        payload = result
        if isinstance(result, str):
            parsed = self._extract_first_json_object(result)
            if parsed is not None:
                payload = parsed
        return self._is_meaningful_result(payload)

    @staticmethod
    def _is_complex_instruction(instruction: str) -> bool:
        lowered = str(instruction or "").lower()
        if not lowered:
            return False
        if "return json only" in lowered:
            return True
        if "collect all visible" in lowered:
            return True
        if "{\"" in lowered and "}" in lowered:
            return True
        if "if a strategy fails" in lowered:
            return True
        return False

    async def _execute_with_llm_react_fallback(
        self,
        instruction: str,
        context: ExecutionContext,
    ) -> dict[str, Any]:
        """Compatibility shim: agentic fallback loop is disabled in Hand runtime."""
        _ = instruction, context
        return {
            "action_type": "llm_react_disabled",
            "success": False,
            "error": "browser_agent_loop_disabled",
            "error_code": "browser_agent_loop_disabled",
            "history": [],
            "current_url": str(self._page.url or "") if self._page is not None else "",
        }

    @staticmethod
    def _resolve_safety_limits(context: ExecutionContext) -> tuple[int, float]:
        metadata = context.metadata if isinstance(context.metadata, dict) else {}
        raw_steps = metadata.get("safety_max_tool_steps", 8)
        raw_duration = metadata.get("safety_max_runtime_sec", 90.0)
        try:
            max_steps = max(1, int(raw_steps))
        except (TypeError, ValueError):
            max_steps = 8
        try:
            max_duration_sec = float(raw_duration)
        except (TypeError, ValueError):
            max_duration_sec = 90.0
        if max_duration_sec <= 0:
            max_duration_sec = 0.01
        return max_steps, max_duration_sec

    async def _collect_page_snapshot(self) -> dict[str, Any]:
        if self._page is None:
            return {"error": "page_not_initialized"}
        try:
            if self._page.is_closed():
                return {"error": "page_closed"}
        except Exception as exc:  # noqa: BLE001
            return {"error": f"page_state_error:{exc}"}

        try:
            snapshot = await self._page.evaluate(
            """
() => {
  const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
  const anchorNodes = Array.from(document.getElementsByTagName('a')).slice(0, 2200);
  const rawLinks = anchorNodes
    .map((item) => ({ href: item.href || '', text: normalize(item.textContent) }))
    .filter((item) => item.href);
  const productHrefRegex = /\\/product\\/|\\/p\\/|dkp-|\\/item\\//i;
  const seenLinks = new Set();
  const productLinks = [];
  const genericLinks = [];
  for (const item of rawLinks) {
    const href = item.href || '';
    if (!href || seenLinks.has(href)) {
      continue;
    }
    seenLinks.add(href);
    if (productHrefRegex.test(href)) {
      productLinks.push(item);
    } else {
      genericLinks.push(item);
    }
    if (productLinks.length >= 140 && genericLinks.length >= 220) {
      break;
    }
  }
  const links = productLinks.concat(genericLinks).slice(0, 220);
  const buttons = Array.from(document.getElementsByTagName('button'))
    .slice(0, 240)
    .map((item) => normalize(item.textContent || ''));
  const inputButtons = Array.from(document.getElementsByTagName('input'))
    .slice(0, 420)
    .filter((item) => {
      const t = (item.type || '').toLowerCase();
      return t === 'button' || t === 'submit';
    })
    .map((item) => normalize(item.value || item.getAttribute('aria-label') || ''));
  const actions = buttons
    .concat(inputButtons)
    .filter((item) => item.length >= 2 && item.length <= 140)
    .slice(0, 140);
  const inputNodes = [];
  for (const tag of ['input', 'textarea', 'select']) {
    const items = Array.from(document.getElementsByTagName(tag)).slice(0, 120);
    for (const item of items) {
      inputNodes.push({
        tag: (item.tagName || '').toLowerCase(),
        type: (item.type || '').toLowerCase(),
        name: item.name || '',
        placeholder: normalize(item.placeholder || ''),
        id: item.id || '',
      });
      if (inputNodes.length >= 80) break;
    }
    if (inputNodes.length >= 80) break;
  }
  const inputs = inputNodes;
  const bodyText = normalize(document.body ? document.body.innerText : '').slice(0, 14000);
  return {
    url: window.location.href,
    title: document.title || '',
    text: bodyText,
    links,
    product_links: productLinks.slice(0, 140),
    actions,
    inputs,
  };
}
            """,
            )
        except Exception as exc:  # noqa: BLE001
            return {"error": f"snapshot_failed:{exc}"}
        return snapshot if isinstance(snapshot, dict) else {"error": "snapshot_invalid"}

    async def _bootstrap_from_instruction(
        self,
        instruction: str,
        context: ExecutionContext,
    ) -> dict[str, Any] | None:
        if self._page is None:
            return None

        current_url = ""
        try:
            current_url = str(self._page.url or "").strip()
        except Exception:
            current_url = ""

        urls = self._extract_urls_from_text(instruction)
        if urls and (not current_url or current_url == "about:blank"):
            target_url = urls[0]
            nav = await self._execute_capability(
                Capability.WEB_NAVIGATE,
                {"url": target_url, "timeout": 90_000, "wait_until": "domcontentloaded"},
                context,
            )
            return {
                "action": "navigate",
                "parameters": {"url": target_url},
                "success": nav.success,
                "error": nav.error,
                "url": nav.data.get("url") if nav.data else target_url,
            }
        return None

    @staticmethod
    def _extract_urls_from_text(text: str) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for raw in re.findall(r"https?://[^\s\"')>]+", text or ""):
            cleaned = BrowserAdapter._sanitize_url(raw)
            if not cleaned:
                continue
            key = cleaned.casefold()
            if key in seen:
                continue
            seen.add(key)
            urls.append(cleaned)
        return urls

    @staticmethod
    def _normalize_host(value: str | None) -> str:
        host = str(value or "").strip().lower()
        if host.startswith("www."):
            host = host[4:]
        return host

    @staticmethod
    def _is_navigate_connection_error(error_text: str) -> bool:
        lowered = str(error_text or "").strip().lower()
        if not lowered:
            return False
        patterns = (
            "net::err_connection_timed_out",
            "net::err_name_not_resolved",
            "net::err_connection_reset",
            "net::err_connection_refused",
            "navigation timeout",
        )
        return any(token in lowered for token in patterns)

    @staticmethod
    def _derive_www_fallback_url(url: str) -> str | None:
        raw = str(url or "").strip()
        if not raw:
            return None
        try:
            parsed = urlparse(raw)
        except Exception:
            return None
        scheme = str(parsed.scheme or "").strip().lower()
        if scheme not in {"http", "https"}:
            return None
        host = str(parsed.hostname or "").strip().lower()
        if not host or host.startswith("www."):
            return None
        # Skip IPs/localhost and non-FQDN hosts.
        if host in {"localhost"} or re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
            return None
        if "." not in host:
            return None
        netloc = f"www.{host}"
        if parsed.port is not None:
            netloc = f"{netloc}:{parsed.port}"
        path = parsed.path or "/"
        rebuilt = parsed._replace(netloc=netloc, path=path)
        return rebuilt.geturl()

    @classmethod
    def _host_in_domains(cls, host: str | None, allowed_domains: set[str]) -> bool:
        normalized_host = cls._normalize_host(host)
        if not normalized_host or not allowed_domains:
            return False
        for domain in allowed_domains:
            normalized_domain = cls._normalize_host(domain)
            if not normalized_domain:
                continue
            if normalized_host == normalized_domain or normalized_host.endswith(f".{normalized_domain}"):
                return True
        return False

    def _candidate_runtime_domains(self, instruction: str, current_url: str) -> set[str]:
        domains: set[str] = {self._normalize_host(item) for item in extract_domains(instruction)}
        current_host = self._normalize_host(urlparse(str(current_url or "")).hostname or "")
        if current_host:
            domains.add(current_host)
        return {item for item in domains if item}

    def _learn_from_step(
        self,
        *,
        action_history: list[dict[str, Any]],
        action_name: str,
        action_plan: dict[str, Any],
        execution: dict[str, Any],
        blocked_actions: set[str],
        blocked_click_targets: set[str],
        recent_errors: list[str],
    ) -> None:
        if execution.get("success", False):
            return

        error_text = str(execution.get("error") or "").strip()
        if error_text:
            recent_errors.append(error_text[:220])
            if len(recent_errors) > 8:
                del recent_errors[:-8]

        recent_same_failures = 0
        for item in action_history[-5:]:
            if item.get("action") != action_name:
                continue
            if item.get("success") is False:
                recent_same_failures += 1
        if recent_same_failures >= 2:
            blocked_actions.add(action_name)

        if action_name == "click_text":
            params = action_plan.get("parameters")
            if isinstance(params, dict):
                text = str(params.get("text") or "").strip()
                if text:
                    blocked_click_targets.add(text.casefold())

    async def _assess_navigation_drift(
        self,
        *,
        instruction: str,
        before_snapshot: dict[str, Any],
        after_snapshot: dict[str, Any],
        action_plan: dict[str, Any],
        action_history: list[dict[str, Any]],
        recent_errors: list[str],
        visual_context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = instruction, action_plan, action_history, recent_errors, visual_context
        before_url = str(before_snapshot.get("url") or "").strip().lower()
        after_url = str(after_snapshot.get("url") or "").strip().lower()
        before_title = str(before_snapshot.get("title") or "").strip().lower()
        after_title = str(after_snapshot.get("title") or "").strip().lower()

        if not after_url:
            return {
                "is_drift": False,
                "confidence": 0.0,
                "reason": "no_after_url",
                "recommended_action": "continue",
            }

        if before_url and before_url == after_url:
            return {
                "is_drift": False,
                "confidence": 0.35,
                "reason": "same_url",
                "recommended_action": "continue",
            }

        before_domain = urlparse(before_url).hostname or ""
        after_domain = urlparse(after_url).hostname or ""
        if before_domain and after_domain and before_domain != after_domain:
            return {
                "is_drift": True,
                "confidence": 0.82,
                "reason": "cross_domain_transition",
                "recommended_action": "go_back",
            }

        before_actions = before_snapshot.get("actions")
        after_actions = after_snapshot.get("actions")
        before_count = len(before_actions) if isinstance(before_actions, list) else 0
        after_count = len(after_actions) if isinstance(after_actions, list) else 0
        if before_count > 0 and after_count == 0 and before_title != after_title:
            return {
                "is_drift": True,
                "confidence": 0.7,
                "reason": "action_surface_collapsed",
                "recommended_action": "go_back",
            }

        return {
            "is_drift": False,
            "confidence": 0.45,
            "reason": "deterministic_transition_ok",
            "recommended_action": "continue",
        }

    def _build_recovery_action_from_drift(
        self,
        *,
        drift: dict[str, Any],
        instruction: str,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
        blocked_actions: set[str],
        blocked_click_targets: set[str],
    ) -> dict[str, Any] | None:
        recommendation = self._normalize_action_name(
            str(drift.get("recommended_action") or "continue"),
        )
        if recommendation == "continue":
            return None
        if recommendation == "search_query":
            query = self._derive_query_from_instruction(instruction)
            if query and "search_query" not in blocked_actions:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "drift_recovery_search",
                }
        if recommendation == "dismiss_popup" and "dismiss_popup" not in blocked_actions:
            return {
                "action": "dismiss_popup",
                "parameters": {},
                "reason": "drift_recovery_dismiss",
            }
        if recommendation == "go_back" and "go_back" not in blocked_actions:
            return {
                "action": "go_back",
                "parameters": {},
                "reason": "drift_recovery_back",
            }
        if recommendation == "scroll" and "scroll" not in blocked_actions:
            return {
                "action": "scroll",
                "parameters": {"direction": "down", "amount": 1400},
                "reason": "drift_recovery_scroll",
            }
        return self._build_recovery_action(
            instruction=instruction,
            snapshot=snapshot,
            action_history=action_history,
            blocked_actions=blocked_actions,
            blocked_click_targets=blocked_click_targets,
        )

    def _build_recovery_action(
        self,
        *,
        instruction: str,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
        blocked_actions: set[str],
        blocked_click_targets: set[str],  # noqa: ARG002
    ) -> dict[str, Any] | None:
        last_action = action_history[-1].get("action") if action_history else ""

        if "dismiss_popup" not in blocked_actions and self._snapshot_has_overlay_hints(snapshot):
            return {"action": "dismiss_popup", "parameters": {}, "reason": "recover_from_overlay"}

        if (
            "search_query" not in blocked_actions
            and self._snapshot_has_search_capability(snapshot)
            and last_action != "search_query"
        ):
            query = self._derive_query_from_instruction(instruction)
            if query:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "recover_with_search_query",
                }

        link_action = self._recovery_navigate_from_links(
            snapshot,
            instruction,
            action_history=action_history,
        )
        if link_action is not None and "navigate" not in blocked_actions:
            return link_action

        if "scroll" not in blocked_actions and last_action != "scroll":
            return {
                "action": "scroll",
                "parameters": {"direction": "down", "amount": 1600},
                "reason": "recover_with_scroll",
            }
        return None

    @staticmethod
    def _snapshot_has_overlay_hints(snapshot: dict[str, Any]) -> bool:
        actions = snapshot.get("actions")
        if not isinstance(actions, list):
            return False
        for item in actions[:100]:
            if BrowserAdapter._has_hint_token(str(item), _DISMISS_TOKENS):
                return True
        return False

    def _recovery_navigate_from_links(
        self,
        snapshot: dict[str, Any],
        instruction: str,
        action_history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        links = snapshot.get("links")
        product_links = snapshot.get("product_links")
        candidate_links: list[dict[str, Any]] = []
        if isinstance(product_links, list):
            candidate_links.extend(item for item in product_links if isinstance(item, dict))
        if isinstance(links, list):
            candidate_links.extend(item for item in links if isinstance(item, dict))
        if not candidate_links:
            return None
        current_url = str(snapshot.get("url") or "")
        current_host = self._normalize_host(urlparse(current_url).hostname or "")
        allowed_domains = self._candidate_runtime_domains(instruction, current_url)
        instruction_tokens = self._instruction_tokens(instruction)
        focus_tokens = self._instruction_tokens(self._derive_query_from_instruction(instruction))
        identifier_tokens = self._product_identifier_tokens(instruction)
        critical_tokens = self._critical_product_tokens(instruction)
        is_product_lookup = self._is_product_lookup_intent(instruction)
        has_explicit_product_links = bool(
            isinstance(product_links, list)
            and any(
                self._is_product_page_url(str(item.get("href") or ""))
                for item in product_links
                if isinstance(item, dict)
            )
        )
        prefer_product_only = is_product_lookup and has_explicit_product_links
        recent_history = action_history or []
        recent_url_signatures = {
            self._loop_url_signature(str(item.get("url") or ""))
            for item in recent_history[-8:]
            if isinstance(item, dict) and str(item.get("url") or "").strip()
        }
        recent_url_signatures = {signature for signature in recent_url_signatures if signature and signature != "none"}
        mismatched_url_signatures = {
            self._loop_url_signature(str(item.get("url") or ""))
            for item in recent_history[-12:]
            if isinstance(item, dict)
            and "target_product_mismatch" in str(item.get("error") or "")
            and str(item.get("url") or "").strip()
        }
        mismatched_url_signatures = {
            signature for signature in mismatched_url_signatures if signature and signature != "none"
        }
        immediate_recent_signatures = {
            self._loop_url_signature(str(item.get("url") or ""))
            for item in recent_history[-2:]
            if isinstance(item, dict) and str(item.get("url") or "").strip()
        }
        immediate_recent_signatures = {
            signature for signature in immediate_recent_signatures if signature and signature != "none"
        }
        best_url = ""
        best_score = 0
        for item in candidate_links[:220]:
            href = self._sanitize_url(str(item.get("href") or ""))
            if not href or href == current_url:
                continue
            href_signature = self._loop_url_signature(href)
            if href_signature in mismatched_url_signatures:
                continue
            is_product_path = self._is_product_page_url(href)
            if prefer_product_only and not is_product_path:
                continue
            if self._is_auth_redirect_url(href):
                continue
            text = str(item.get("text") or "")
            decoded_href = unquote(href)
            tokens = self._instruction_tokens(f"{text} {decoded_href}")
            overlap = len(instruction_tokens & tokens)
            score = overlap * 10
            focus_overlap = len(focus_tokens & tokens) if focus_tokens else 0
            identifier_overlap = len(identifier_tokens & tokens) if identifier_tokens else 0
            critical_overlap = len(critical_tokens & tokens) if critical_tokens else 0
            if focus_tokens:
                score += focus_overlap * 12
                if focus_overlap == 0:
                    score -= 10
            if identifier_tokens:
                score += identifier_overlap * 22
                if identifier_overlap == 0:
                    score -= 12
            if critical_tokens:
                score += critical_overlap * 30
                if critical_overlap == 0:
                    score -= 20
            host = self._normalize_host(urlparse(href).hostname or "")
            if host:
                if allowed_domains:
                    if self._host_in_domains(host, allowed_domains):
                        score += 8
                    else:
                        score -= 36
                elif current_host:
                    if host == current_host or host.endswith(f".{current_host}"):
                        score += 4
                    else:
                        score -= 16
            lowered = href.lower()
            if is_product_path:
                score += 42
                if identifier_tokens and identifier_overlap == 0:
                    score -= 18
                if critical_tokens and critical_overlap == 0:
                    score -= 20
            elif is_product_lookup:
                score -= 34
            if is_product_lookup and self._is_low_value_product_navigation_url(href):
                score -= 40
            if any(pattern in lowered for pattern in _TRACKING_URL_HINTS):
                score -= 10
            if focus_overlap == 0 and any(pattern in lowered for pattern in _LOW_VALUE_PATH_HINTS):
                score -= 8
            if identifier_tokens and identifier_overlap == 0 and any(pattern in lowered for pattern in _CATEGORY_PATH_HINTS):
                score -= 12
            if any(pattern in lowered for pattern in ("/tags/", "/brand/")):
                score -= 14
            if any(pattern in lowered for pattern in _CATEGORY_PATH_HINTS):
                score -= 8
            if is_product_path and identifier_overlap > 0:
                score += 20
            if href_signature in recent_url_signatures:
                score -= 22
            if href_signature in immediate_recent_signatures:
                score -= 10
            if score > best_score:
                best_score = score
                best_url = href
        min_score = 18 if (identifier_tokens or prefer_product_only) else 8
        if best_url and best_score >= min_score:
            return {
                "action": "navigate",
                "parameters": {"url": best_url, "timeout": 90_000},
                "reason": "recover_with_best_link",
            }
        return None

    async def _collect_visual_context(
        self,
        *,
        instruction: str,
        action_history: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if self._eye is None or self._page is None:
            return {}
        try:
            self._eye.set_browser_page(self._page)
            current_step = (
                str(action_history[-1].get("action") or "initial")
                if action_history
                else "initial"
            )
            observation = await asyncio.wait_for(
                self._eye.observe(
                    domain="web",
                    context={"goal": instruction, "current_step": current_step},
                    source="browser",
                ),
                timeout=8.0,
            )
        except asyncio.TimeoutError:
            return {"error": "eye_observation_timeout"}
        except Exception as exc:  # noqa: BLE001
            logger.debug("Eye observation unavailable for browser step", error=str(exc))
            return {"error": str(exc)}

        elements: list[dict[str, Any]] = []
        for element in observation.elements[:14]:
            label = re.sub(r"\s+", " ", str(element.text or element.value or "")).strip()
            elements.append(
                {
                    "type": element.type.value,
                    "text": label[:120],
                    "visible": bool(element.is_visible),
                    "enabled": bool(element.is_enabled),
                },
            )

        blockers = [
            blocker.type.value
            for blocker in observation.blockers[:6]
        ]

        return {
            "page_type": str(observation.page_type or ""),
            "state": observation.state.value,
            "has_captcha": bool(observation.has_captcha),
            "requires_login": bool(observation.requires_login),
            "blockers": blockers,
            "elements": elements,
            "text_excerpt": str(observation.text_content or "")[:800],
            "screenshot_ref": str(observation.screenshot_ref or ""),
            "page_url": str(observation.page_url or ""),
        }

    async def _extract_structured_result_with_llm(
        self,
        *,
        instruction: str,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
        lessons: list[dict[str, Any]],
        visual_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        _ = action_history, lessons, visual_context
        task = str(instruction or "").lower()
        page_text = str(snapshot.get("text") or "")
        page_url = str(snapshot.get("url") or "")
        page_title = str(snapshot.get("title") or "")

        # Deterministic extraction path: if page text contains embedded JSON, use it.
        embedded = self._extract_first_json_object(page_text)
        if isinstance(embedded, dict) and self._is_meaningful_result(embedded):
            return {
                "complete": True,
                "result": embedded,
                "reason": "embedded_json_detected",
            }

        asks_structured = any(
            token in task
            for token in ("json", "extract", "collect", "offers", "structured", "schema")
        )
        if asks_structured:
            return {
                "complete": False,
                "result": None,
                "reason": "structured_payload_not_ready",
            }

        if page_text.strip():
            return {
                "complete": True,
                "result": {
                    "url": page_url,
                    "title": page_title,
                    "text_excerpt": page_text[:1000],
                },
                "reason": "deterministic_text_excerpt",
            }

        return {
            "complete": False,
            "result": None,
            "reason": "no_extractable_content",
        }

    async def _decide_next_action_with_brain(
        self,
        *,
        instruction: str,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
        extraction_reason: str,
        lessons: list[dict[str, Any]],
        visual_context: dict[str, Any] | None = None,
        blocked_actions: set[str] | None = None,
        blocked_click_targets: set[str] | None = None,
        recent_errors: list[str] | None = None,
    ) -> dict[str, Any]:
        _ = extraction_reason, lessons
        blocked_actions = blocked_actions or set()
        blocked_click_targets = blocked_click_targets or set()
        recent_errors = recent_errors or []
        visual_context = visual_context or {}

        blockers = visual_context.get("blockers")
        if isinstance(blockers, list) and blockers and "dismiss_popup" not in blocked_actions:
            return {
                "action": "dismiss_popup",
                "parameters": {},
                "reason": "deterministic_blocker_recovery",
            }

        if any("captcha" in str(err).lower() for err in recent_errors):
            return {
                "action": "wait",
                "parameters": {"timeout": 2500},
                "reason": "captcha_or_gate_detected",
            }

        current_url = str(snapshot.get("url") or "")
        current_url_lower = current_url.lower()
        is_product_lookup = self._is_product_lookup_intent(instruction)
        identifier_tokens = self._product_identifier_tokens(instruction)
        critical_tokens = self._critical_product_tokens(instruction)
        history_has_search_success = any(
            item.get("action") == "search_query" and bool(item.get("success"))
            for item in action_history
        )
        history_has_search_navigation_success = any(
            item.get("action") == "navigate"
            and bool(item.get("success"))
            and "product_search_url" in str(item.get("reason") or "")
            for item in action_history
        )
        if is_product_lookup and "search_query" not in blocked_actions and self._snapshot_has_search_capability(snapshot):
            query = self._derive_query_from_instruction(instruction)
            if query and not history_has_search_success:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "deterministic_product_search_bootstrap",
                }
            current_tokens = self._instruction_tokens(current_url)
            url_identifier_overlap = len(identifier_tokens & current_tokens) if identifier_tokens else 0
            url_critical_overlap = len(critical_tokens & current_tokens) if critical_tokens else 0
            on_product_page = any(pattern in current_url_lower for pattern in ("/product/", "/p/", "dkp-"))
            if query and on_product_page and critical_tokens and url_critical_overlap == 0:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "deterministic_refine_product_search",
                }
            if query and on_product_page and not critical_tokens and identifier_tokens and url_identifier_overlap == 0:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "deterministic_refine_product_search",
                }
        if is_product_lookup and "navigate" not in blocked_actions:
            query = self._derive_query_from_instruction(instruction)
            search_url = self._build_site_search_url(current_url, query)
            if query and search_url and not history_has_search_success and not history_has_search_navigation_success:
                return {
                    "action": "navigate",
                    "parameters": {"url": search_url, "timeout": 90_000},
                    "reason": "deterministic_product_search_url_bootstrap",
                }
            current_tokens = self._instruction_tokens(current_url)
            url_identifier_overlap = len(identifier_tokens & current_tokens) if identifier_tokens else 0
            url_critical_overlap = len(critical_tokens & current_tokens) if critical_tokens else 0
            on_product_page = any(pattern in current_url_lower for pattern in ("/product/", "/p/", "dkp-"))
            if query and search_url and on_product_page and critical_tokens and url_critical_overlap == 0:
                return {
                    "action": "navigate",
                    "parameters": {"url": search_url, "timeout": 90_000},
                    "reason": "deterministic_refine_product_search_url",
                }
            if query and search_url and on_product_page and not critical_tokens and identifier_tokens and url_identifier_overlap == 0:
                return {
                    "action": "navigate",
                    "parameters": {"url": search_url, "timeout": 90_000},
                    "reason": "deterministic_refine_product_search_url",
                }

        if self._snapshot_has_search_capability(snapshot) and "search_query" not in blocked_actions:
            query = self._derive_query_from_instruction(instruction)
            if query:
                return {
                    "action": "search_query",
                    "parameters": {"query": query},
                    "reason": "deterministic_search_strategy",
                }

        if "navigate" not in blocked_actions:
            link_action = self._recovery_navigate_from_links(
                snapshot,
                instruction,
                action_history=action_history,
            )
            if isinstance(link_action, dict):
                link_action = dict(link_action)
                link_action["reason"] = "deterministic_link_follow_scored"
                return link_action

        actions = snapshot.get("actions")
        if isinstance(actions, list):
            for item in actions[:40]:
                target = str(item or "").strip()
                if not target:
                    continue
                if is_product_lookup:
                    if self._has_hint_token(target, _AUTH_UI_TOKENS):
                        continue
                    target_tokens = self._instruction_tokens(target)
                    if target_tokens and not (
                        (identifier_tokens and identifier_tokens & target_tokens)
                        or (critical_tokens and critical_tokens & target_tokens)
                    ):
                        continue
                if target.casefold() in blocked_click_targets:
                    continue
                if "click_text" in blocked_actions:
                    break
                return {
                    "action": "click_text",
                    "parameters": {"text": target[:80]},
                    "reason": "deterministic_click_candidate",
                }

        if "scroll" not in blocked_actions:
            return {
                "action": "scroll",
                "parameters": {"direction": "down", "amount": 1200},
                "reason": "deterministic_scroll_probe",
            }
        return {"action": "wait", "parameters": {"timeout": 1500}, "reason": "deterministic_wait_fallback"}

    async def _decide_next_action_with_llm(
        self,
        *,
        instruction: str,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
        extraction_reason: str,
        lessons: list[dict[str, Any]],
        visual_context: dict[str, Any] | None = None,
        blocked_actions: set[str] | None = None,
        blocked_click_targets: set[str] | None = None,
        recent_errors: list[str] | None = None,
    ) -> dict[str, Any]:
        _ = extraction_reason, lessons
        return await self._decide_next_action_with_brain(
            instruction=instruction,
            snapshot=snapshot,
            action_history=action_history,
            extraction_reason="llm_disabled_deterministic_fallback",
            lessons=[],
            visual_context=visual_context,
            blocked_actions=blocked_actions,
            blocked_click_targets=blocked_click_targets,
            recent_errors=recent_errors,
        )

    @staticmethod
    def _coerce_action_plan(
        action_plan: dict[str, Any],
        snapshot: dict[str, Any],
        *,
        instruction: str,
        blocked_actions: set[str] | None = None,
        blocked_click_targets: set[str] | None = None,
    ) -> dict[str, Any]:
        blocked_actions = blocked_actions or set()
        blocked_click_targets = blocked_click_targets or set()
        action = BrowserAdapter._normalize_action_name(str(action_plan.get("action") or ""))
        params = action_plan.get("parameters")
        parameters = dict(params) if isinstance(params, dict) else {}
        reason = str(action_plan.get("reason") or "")

        if action in blocked_actions:
            if action != "search_query" and BrowserAdapter._snapshot_has_search_capability(snapshot):
                query = BrowserAdapter._derive_query_from_instruction(instruction)
                if query:
                    return {
                        "action": "search_query",
                        "parameters": {"query": query[:180]},
                        "reason": "blocked_action_switch_to_search",
                    }
            return {
                "action": "scroll",
                "parameters": {"direction": "down", "amount": 1200},
                "reason": "blocked_action_switch_to_scroll",
            }

        if action == "search_query":
            query = str(parameters.get("query") or parameters.get("text") or "").strip()
            if not query:
                query = BrowserAdapter._derive_query_from_instruction(instruction)
            if not query:
                return {
                    "action": "scroll",
                    "parameters": {"direction": "down", "amount": 1200},
                    "reason": "missing_search_query",
                }
            return {"action": "search_query", "parameters": {"query": query[:180]}, "reason": reason}

        if action == "dismiss_popup":
            text = str(parameters.get("text") or "").strip()
            if text:
                return {"action": "dismiss_popup", "parameters": {"text": text}, "reason": reason}
            options_raw = snapshot.get("actions")
            options = (
                [str(item).strip() for item in options_raw if str(item).strip()]
                if isinstance(options_raw, list)
                else []
            )
            candidates = [item for item in options if BrowserAdapter._has_hint_token(item, _DISMISS_TOKENS)][:4]
            return {
                "action": "dismiss_popup",
                "parameters": {"candidates": candidates},
                "reason": reason or "dismiss_overlay",
            }

        if action == "go_back":
            return {"action": "go_back", "parameters": {}, "reason": reason or "recover_with_back"}

        if action != "click_text":
            return {"action": action, "parameters": parameters, "reason": reason}

        options_raw = snapshot.get("actions")
        options = (
            [str(item).strip() for item in options_raw if str(item).strip()]
            if isinstance(options_raw, list)
            else []
        )
        text = str(parameters.get("text") or "").strip()
        if text and text.casefold() in blocked_click_targets:
            text = ""
        if (not text or len(text) > 64) and options:
            filtered_options = [
                option for option in options
                if option.casefold() not in blocked_click_targets
            ]
            text = BrowserAdapter._pick_best_option(text, filtered_options or options)
        if text and options and not any(text in option or option in text for option in options):
            filtered_options = [
                option for option in options
                if option.casefold() not in blocked_click_targets
            ]
            candidate = BrowserAdapter._pick_best_option(text, filtered_options or options)
            if candidate:
                text = candidate
        if not text:
            return {
                "action": "scroll",
                "parameters": {"direction": "down", "amount": 1200},
                "reason": "invalid_click_text",
            }
        return {"action": "click_text", "parameters": {"text": text}, "reason": reason}

    @staticmethod
    def _is_plausible_action_plan(action_plan: dict[str, Any]) -> bool:
        allowed_actions = {
            "navigate",
            "click_text",
            "type_text",
            "search_query",
            "dismiss_popup",
            "go_back",
            "scroll",
            "wait",
            "done",
            "stop",
        }
        action = str(action_plan.get("action") or "").strip().lower()
        if action not in allowed_actions:
            return False
        params = action_plan.get("parameters")
        return isinstance(params, dict)

    @staticmethod
    def _pick_best_option(seed: str, options: list[str]) -> str:
        seed_tokens = set(re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", (seed or "").lower()))
        best_score = -1
        best = ""
        for option in options[:80]:
            option_tokens = set(re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", option.lower()))
            overlap = len(seed_tokens & option_tokens)
            score = overlap * 10
            if len(option) <= 48:
                score += 2
            if score > best_score:
                best_score = score
                best = option
        return best

    @staticmethod
    def _normalize_action_name(value: str) -> str:
        action = str(value or "").strip().lower()
        alias = {
            "search": "search_query",
            "search_box": "search_query",
            "search_product": "search_query",
            "type_search": "search_query",
            "dismiss": "dismiss_popup",
            "close_popup": "dismiss_popup",
            "dismiss_overlay": "dismiss_popup",
            "back": "go_back",
            "previous": "go_back",
            "go.back": "go_back",
        }
        return alias.get(action, action)

    @staticmethod
    def _derive_query_from_instruction(instruction: str) -> str:
        raw = str(instruction or "").strip()
        if not raw:
            return ""
        goal_match = re.search(r"\bGOAL:\s*(.+)", raw, flags=re.IGNORECASE | re.DOTALL)
        if goal_match:
            goal_block = goal_match.group(1)
            goal_block = re.split(
                r"\n\s*(?:Do not|Don't|Important|If multiple|Only|Then)\b",
                goal_block,
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0]
            goal_candidate = goal_block.strip()
            if goal_candidate:
                raw = goal_candidate
        quoted: list[str] = []
        for pattern in (r"'([^']+)'", r'"([^"]+)"'):
            quoted.extend(match.strip() for match in re.findall(pattern, raw) if match.strip())
        if quoted:
            return max(quoted, key=len)[:180]
        if len(raw) > 120:
            tokens = re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", raw.lower())
            compact: list[str] = []
            seen: set[str] = set()
            for token in tokens:
                if token in seen:
                    continue
                keep = any(ch.isdigit() for ch in token) or token in _PRODUCT_QUERY_SIGNAL_TERMS
                if not keep:
                    continue
                seen.add(token)
                compact.append(token)
                if len(compact) >= 12:
                    break
            if len(compact) >= 3:
                return " ".join(compact)[:180]
        return raw[:180]

    @staticmethod
    def _build_site_search_url(current_url: str, query: str) -> str:
        cleaned_query = str(query or "").strip()
        if not cleaned_query:
            return ""
        parsed = urlparse(str(current_url or ""))
        host = str(parsed.hostname or "").lower()
        if not host:
            return ""
        netloc = parsed.netloc or host
        scheme = parsed.scheme or "https"
        encoded = quote_plus(cleaned_query[:180])
        # Build search URL with host-agnostic heuristics; avoid site-specific hard-coding.
        path = str(parsed.path or "").strip()
        if re.search(r"/search/?$", path, re.IGNORECASE):
            search_path = path
        elif path.endswith("/"):
            search_path = "/search/"
        else:
            search_path = "/search/"
        if not search_path.startswith("/"):
            search_path = f"/{search_path}"
        return f"{scheme}://{netloc}{search_path}?q={encoded}"

    @staticmethod
    def _has_hint_token(text: str, tokens: set[str]) -> bool:
        lowered = str(text or "").lower()
        return any(token in lowered for token in tokens)

    @staticmethod
    def _is_meaningful_result(result: Any) -> bool:  # noqa: ANN401
        if result is None:
            return False
        if isinstance(result, dict):
            if not result:
                return False
            offers = result.get("offers")
            if isinstance(offers, list):
                return len(offers) > 0
            return any(BrowserAdapter._is_meaningful_result(value) for value in result.values())
        if isinstance(result, (list, tuple, set)):
            return len(result) > 0
        if isinstance(result, str):
            return bool(result.strip())
        return True

    @staticmethod
    def _snapshot_has_search_capability(snapshot: dict[str, Any]) -> bool:
        actions = snapshot.get("actions")
        if isinstance(actions, list):
            for item in actions[:80]:
                if BrowserAdapter._has_hint_token(str(item), _SEARCH_TOKENS):
                    return True

        inputs = snapshot.get("inputs")
        if isinstance(inputs, list):
            for item in inputs[:80]:
                if isinstance(item, dict):
                    haystack = " ".join(
                        part
                        for part in [
                            str(item.get("tag") or ""),
                            str(item.get("type") or ""),
                            str(item.get("name") or ""),
                            str(item.get("placeholder") or ""),
                            str(item.get("id") or ""),
                        ]
                        if part
                    )
                else:
                    haystack = str(item)
                if BrowserAdapter._has_hint_token(haystack, _SEARCH_TOKENS):
                    return True
        return False

    def _should_force_search(
        self,
        *,
        action_name: str,
        action_history: list[dict[str, Any]],
        snapshot: dict[str, Any],
        stale_url_cycles: int,
    ) -> bool:
        if action_name not in {"click_text", "scroll", "wait", "done", "stop"}:
            return False
        if any(item.get("action") == "search_query" and item.get("success") for item in action_history):
            return False
        if not self._snapshot_has_search_capability(snapshot):
            return False
        recent = action_history[-4:]
        failed_clicks = [
            item
            for item in recent
            if item.get("action") == "click_text" and item.get("success") is False
        ]
        if stale_url_cycles >= 1:
            return True
        return len(failed_clicks) >= 2

    @staticmethod
    def _instruction_tokens(text: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", (text or "").lower())
            if len(token) >= 3
        }

    def _product_identifier_tokens(self, instruction: str) -> set[str]:
        query_tokens = self._instruction_tokens(self._derive_query_from_instruction(instruction))
        instruction_tokens = self._instruction_tokens(instruction)
        merged_tokens = query_tokens | instruction_tokens
        identifiers: set[str] = set()
        for token in merged_tokens:
            if token in _PRODUCT_IDENTIFIER_STOPWORDS:
                continue
            if any(ch.isdigit() for ch in token):
                identifiers.add(token)
                continue
            if token in _PRODUCT_IDENTIFIER_KEYWORDS:
                identifiers.add(token)
        return identifiers

    def _critical_product_tokens(self, instruction: str) -> set[str]:
        query_tokens = self._instruction_tokens(self._derive_query_from_instruction(instruction))
        critical: set[str] = set()
        for token in query_tokens:
            if token in _CRITICAL_PRODUCT_TOKENS:
                critical.add(token)
                continue
            if re.search(r"[a-z]+\d+|\d+[a-z]+", token):
                critical.add(token)
        return critical

    @staticmethod
    def _is_product_lookup_intent(instruction: str) -> bool:
        lowered = str(instruction or "").casefold()
        return any(token in lowered for token in _PRODUCT_INTENT_HINTS)

    @staticmethod
    def _is_product_page_url(url: str) -> bool:
        lowered = str(url or "").strip().lower()
        if not lowered:
            return False
        return any(marker in lowered for marker in ("/product/", "/p/", "dkp-"))

    @staticmethod
    def _is_low_value_product_navigation_url(url: str) -> bool:
        lowered = str(url or "").strip().lower()
        if not lowered:
            return False
        if BrowserAdapter._is_product_page_url(lowered):
            return False
        return any(pattern in lowered for pattern in _CATEGORY_PATH_HINTS) or any(
            pattern in lowered for pattern in ("/tags/", "/brand/")
        )

    @staticmethod
    def _is_auth_redirect_url(url: str) -> bool:
        lowered = str(url or "").strip().lower()
        if not lowered:
            return False
        parsed = urlparse(lowered)
        host = str(parsed.hostname or "")
        path = str(parsed.path or "")
        if host.startswith("auth.") or host.startswith("login."):
            return True
        return any(pattern in path for pattern in _AUTH_PATH_HINTS)

    def _product_match_verdict(
        self,
        *,
        instruction: str,
        snapshot: dict[str, Any],
        require_product_page: bool,
    ) -> dict[str, Any]:
        if not self._is_product_lookup_intent(instruction):
            return {
                "match": True,
                "reason": "not_product_lookup",
                "on_product_page": False,
                "critical_overlap": 0,
                "identifier_overlap": 0,
                "model_signature_overlap": 0,
            }

        url = str(snapshot.get("url") or snapshot.get("current_url") or "")
        title = str(snapshot.get("title") or snapshot.get("page_title") or "")
        text = str(snapshot.get("text") or snapshot.get("text_content") or "")
        candidate_tokens = self._instruction_tokens(f"{url} {title} {text[:1200]}")
        critical_tokens = self._critical_product_tokens(instruction)
        identifier_tokens = self._product_identifier_tokens(instruction)
        model_signature_tokens = {
            token
            for token in critical_tokens
            if token in _PRODUCT_MODEL_SIGNATURE_HINTS
            or re.search(r"[a-z]+\d+|\d+[a-z]+", token)
        }

        critical_overlap = len(critical_tokens & candidate_tokens) if critical_tokens else 0
        identifier_overlap = len(identifier_tokens & candidate_tokens) if identifier_tokens else 0
        model_signature_overlap = len(model_signature_tokens & candidate_tokens) if model_signature_tokens else 0
        on_product_page = self._is_product_page_url(url)

        match = True
        reason = "product_target_matched"
        if require_product_page and not on_product_page:
            match = False
            reason = "product_page_not_reached"
        elif model_signature_tokens and model_signature_overlap == 0:
            match = False
            reason = "model_signature_mismatch"
        elif critical_tokens and critical_overlap == 0:
            match = False
            reason = "critical_tokens_mismatch"
        elif not critical_tokens and identifier_tokens and identifier_overlap == 0:
            match = False
            reason = "identifier_tokens_mismatch"

        return {
            "match": match,
            "reason": reason,
            "on_product_page": on_product_page,
            "critical_overlap": critical_overlap,
            "identifier_overlap": identifier_overlap,
            "model_signature_overlap": model_signature_overlap,
            "critical_token_count": len(critical_tokens),
            "identifier_token_count": len(identifier_tokens),
            "model_signature_token_count": len(model_signature_tokens),
        }

    @staticmethod
    def _loop_url_signature(url: str) -> str:
        sanitized = BrowserAdapter._sanitize_url(str(url or ""))
        if not sanitized:
            return "none"
        parsed = urlparse(sanitized)
        host = str(parsed.hostname or "").lower()
        path = re.sub(r"/{2,}", "/", unquote(str(parsed.path or "/")).lower()).rstrip("/")
        if not path:
            path = "/"
        q_value = ""
        if parsed.query:
            try:
                q_value = str(parse_qs(parsed.query).get("q", [""])[0] or "")
            except Exception:  # noqa: BLE001
                q_value = ""
        q_tokens = re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", q_value.lower())
        q_sig = "-".join(q_tokens[:4])
        return f"{host}{path}|q={q_sig}" if q_sig else f"{host}{path}"

    def _build_web_agent_loop_fingerprint(
        self,
        *,
        snapshot: dict[str, Any],
        action_history: list[dict[str, Any]],
    ) -> str:
        current_url = str(snapshot.get("url") or snapshot.get("current_url") or "")
        last_action = action_history[-1] if action_history else {}
        payload = {
            "url_sig": self._loop_url_signature(current_url),
            "last_action": str(last_action.get("action") or ""),
            "last_reason": str(last_action.get("reason") or ""),
            "last_error": str(last_action.get("error") or "").split(":", 1)[0][:80],
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:18]

    def _is_loop_guard_triggered(
        self,
        *,
        fingerprint_window: deque[str],
        fingerprint: str,
        action_history: list[dict[str, Any]],
    ) -> bool:
        if not fingerprint:
            return False
        repeats = sum(1 for item in fingerprint_window if item == fingerprint)
        if repeats >= 3:
            return True

        recent = action_history[-6:]
        mismatch_count = sum(
            1
            for item in recent
            if "target_product_mismatch" in str(item.get("error") or "")
        )
        if mismatch_count >= 2:
            return True

        link_follow_actions = [
            item
            for item in recent
            if str(item.get("reason") or "").strip() == "deterministic_link_follow_scored"
        ]
        if len(link_follow_actions) >= 3:
            url_sigs = {
                self._loop_url_signature(str(item.get("url") or ""))
                for item in link_follow_actions
                if str(item.get("url") or "").strip()
            }
            if len(url_sigs) <= 2:
                return True
        return False

    def _load_runtime_lessons(self, instruction: str, *, max_items: int = 4) -> list[dict[str, Any]]:
        path = self._adaptive_lessons_path
        if not path.exists():
            return []
        target_tokens = self._instruction_tokens(instruction)
        if not target_tokens:
            return []

        try:
            with path.open("r", encoding="utf-8") as handle:
                recent_lines = deque(handle, maxlen=400)
        except OSError:
            return []

        scored: list[tuple[int, dict[str, Any]]] = []
        for line in reversed(recent_lines):
            raw = line.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            lesson_instruction = str(row.get("instruction") or "")
            lesson_tokens = self._instruction_tokens(lesson_instruction)
            overlap = len(target_tokens & lesson_tokens)
            if overlap <= 0:
                continue
            scored.append(
                (
                    overlap,
                    {
                        "success": bool(row.get("success", False)),
                        "reason": str(row.get("reason") or ""),
                        "last_action": str(row.get("last_action") or ""),
                        "last_error": str(row.get("last_error") or ""),
                        "final_url": str(row.get("final_url") or ""),
                    },
                ),
            )
        scored.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in scored[:max_items]]

    def _save_runtime_lesson(
        self,
        *,
        instruction: str,
        success: bool,
        history: list[dict[str, Any]],
        reason: str,
        final_url: str,
    ) -> None:
        path = self._adaptive_lessons_path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            last_action = history[-1] if history else {}
            payload = {
                "timestamp": time.time(),
                "instruction": instruction,
                "success": success,
                "reason": reason[:300],
                "final_url": final_url,
                "last_action": str(last_action.get("action") or ""),
                "last_error": str(last_action.get("error") or ""),
                "history_size": len(history),
            }
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False))
                handle.write("\n")
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to persist runtime lesson", error=str(exc))

    async def _execute_llm_action(
        self,
        action_plan: dict[str, Any],
        context: ExecutionContext,
    ) -> dict[str, Any]:
        action = str(action_plan.get("action") or "").strip().lower()
        params = action_plan.get("parameters")
        parameters = dict(params) if isinstance(params, dict) else {}

        try:
            if action == "navigate":
                url = self._sanitize_url(str(parameters.get("url") or ""))
                if not url:
                    return {"action_type": action, "success": False, "error": "missing_url"}
                timeout = parameters.get("timeout", 90_000)
                result = await self._execute_capability(
                    Capability.WEB_NAVIGATE,
                    {"url": url, "timeout": timeout, "wait_until": "domcontentloaded"},
                    context,
                )
                result = await self._post_action_runtime_guard(
                    capability=Capability.WEB_NAVIGATE,
                    result=result,
                    context=context,
                )
                result_data = result.data if isinstance(result.data, dict) else {}
                return {
                    "action_type": action,
                    "success": result.success,
                    "error": result.error,
                    "url": str(result_data.get("current_url") or result_data.get("url") or ""),
                }
            if action == "click_text":
                text = str(parameters.get("text") or "").strip()
                if not text:
                    return {"action_type": action, "success": False, "error": "missing_text"}
                result = await self._execute_capability(
                    Capability.WEB_CLICK,
                    {"text": text},
                    context,
                )
                if not result.success and self._error_suggests_overlay(result.error or ""):
                    dismissed, dismiss_error = await self._dismiss_overlay("", [])
                    if dismissed:
                        retry = await self._execute_capability(
                            Capability.WEB_CLICK,
                            {"text": text},
                            context,
                        )
                        retry = await self._post_action_runtime_guard(
                            capability=Capability.WEB_CLICK,
                            result=retry,
                            context=context,
                        )
                        return {
                            "action_type": action,
                            "success": retry.success,
                            "error": retry.error,
                            "recovered_with_dismiss": True,
                        }
                    if dismiss_error:
                        return {
                            "action_type": action,
                            "success": False,
                            "error": f"{result.error}; dismiss_error={dismiss_error}",
                        }
                result = await self._post_action_runtime_guard(
                    capability=Capability.WEB_CLICK,
                    result=result,
                    context=context,
                )
                return {
                    "action_type": action,
                    "success": result.success,
                    "error": result.error,
                }
            if action == "type_text":
                text = str(parameters.get("text") or "").strip()
                if not text:
                    return {"action_type": action, "success": False, "error": "missing_text"}
                if self._page is None:
                    return {"action_type": action, "success": False, "error": "page_not_ready"}
                await self._page.keyboard.type(text)
                return {"action_type": action, "success": True}
            if action == "search_query":
                query = str(parameters.get("query") or "").strip()
                if not query:
                    return {"action_type": action, "success": False, "error": "missing_query"}
                search_ok, search_meta = await self._run_search_query(query)
                if search_ok:
                    guard_probe = CapabilityResult.ok(
                        {
                            "url": str(search_meta.get("url") or ""),
                            "current_url": str(search_meta.get("url") or ""),
                        },
                    )
                    guard_result = await self._post_action_runtime_guard(
                        capability=Capability.WEB_NAVIGATE,
                        result=guard_probe,
                        context=context,
                    )
                    if not guard_result.success:
                        guarded_data = guard_result.data if isinstance(guard_result.data, dict) else {}
                        return {
                            "action_type": action,
                            "success": False,
                            "error": guard_result.error,
                            "url": str(guarded_data.get("current_url") or search_meta.get("url") or ""),
                        }
                return {
                    "action_type": action,
                    "success": search_ok,
                    "error": search_meta.get("error"),
                    "url": search_meta.get("url"),
                }
            if action == "dismiss_popup":
                text = str(parameters.get("text") or "").strip()
                candidate_values = parameters.get("candidates")
                candidates = (
                    [str(item).strip() for item in candidate_values if str(item).strip()]
                    if isinstance(candidate_values, list)
                    else []
                )
                dismiss_ok, dismiss_error = await self._dismiss_overlay(text, candidates)
                return {
                    "action_type": action,
                    "success": dismiss_ok,
                    "error": dismiss_error,
                }
            if action == "go_back":
                if self._page is None:
                    return {"action_type": action, "success": False, "error": "page_not_ready"}
                try:
                    response = await self._page.go_back(wait_until="domcontentloaded", timeout=45_000)
                    await self._page.wait_for_timeout(450)
                    if response is None:
                        return {"action_type": action, "success": False, "error": "no_history_entry", "url": str(self._page.url or "")}
                    guard_probe = CapabilityResult.ok({"url": str(self._page.url or "")})
                    guard_result = await self._post_action_runtime_guard(
                        capability=Capability.WEB_NAVIGATE,
                        result=guard_probe,
                        context=context,
                    )
                    guarded_data = guard_result.data if isinstance(guard_result.data, dict) else {}
                    return {
                        "action_type": action,
                        "success": guard_result.success,
                        "error": guard_result.error,
                        "url": str(guarded_data.get("current_url") or self._page.url or ""),
                    }
                except Exception as exc:  # noqa: BLE001
                    return {"action_type": action, "success": False, "error": str(exc), "url": str(self._page.url or "")}
            if action == "scroll":
                direction = str(parameters.get("direction") or "down")
                amount = parameters.get("amount", 1200)
                result = await self._execute_capability(
                    Capability.WEB_SCROLL,
                    {"direction": direction, "amount": amount},
                    context,
                )
                return {
                    "action_type": action,
                    "success": result.success,
                    "error": result.error,
                }
            if action == "wait":
                timeout = parameters.get("timeout", 2000)
                result = await self._execute_capability(
                    Capability.WEB_WAIT,
                    {"timeout": timeout},
                    context,
                )
                return {
                    "action_type": action,
                    "success": result.success,
                    "error": result.error,
                }
            if action in {"done", "stop"}:
                return {"action_type": action, "success": True}
            return {"action_type": action or "unknown", "success": False, "error": "unsupported_action"}
        except Exception as exc:  # noqa: BLE001
            return {"action_type": action or "unknown", "success": False, "error": str(exc)}

    async def _run_search_query(self, query: str) -> tuple[bool, dict[str, str]]:
        if self._page is None:
            return False, {"error": "page_not_ready", "url": ""}
        meta: dict[str, str] = {"error": "search_input_not_found", "url": str(self._page.url or "")}
        ok, meta = await self._fill_search_input_and_submit(query)
        if ok:
            return True, meta
        dismissed, _ = await self._dismiss_overlay("", [])
        if dismissed:
            ok, meta = await self._fill_search_input_and_submit(query)
            if ok:
                return True, meta

        opened_search = await self._open_search_surface()
        if opened_search:
            ok, meta = await self._fill_search_input_and_submit(query)
            if ok:
                return True, meta

        snapshot = await self._collect_page_snapshot()
        actions = snapshot.get("actions")
        candidates = (
            [str(item).strip() for item in actions if str(item).strip()]
            if isinstance(actions, list)
            else []
        )
        search_triggers = [
            item
            for item in candidates
            if self._has_hint_token(item, _SEARCH_TOKENS)
        ][:6]

        for trigger in search_triggers:
            try:
                await self._page.get_by_text(trigger).first.click(timeout=1_800)
                await self._page.wait_for_timeout(350)
            except Exception:
                continue
            ok, meta = await self._fill_search_input_and_submit(query)
            if ok:
                return True, meta

        # Generic fallback strategy: try common on-site query URLs.
        navigated, nav_meta = await self._navigate_site_search_candidate(query)
        if navigated:
            return True, nav_meta

        # Last resort: external site-scoped search to find a target URL dynamically.
        external_ok, external_meta = await self._navigate_via_external_site_search(query)
        if external_ok:
            return True, external_meta

        return False, meta

    async def _open_search_surface(self) -> bool:
        if self._page is None:
            return False
        page = self._page
        if await self._is_search_surface_active():
            return True

        dismissed, _ = await self._dismiss_overlay("", [])
        if dismissed and await self._is_search_surface_active():
            return True
        # Prefer robust accessibility-based interactions over DOM selectors.
        for token in list(_SEARCH_TOKENS)[:8]:
            token_text = str(token).strip()
            if not token_text:
                continue
            candidates = [
                page.get_by_role("button", name=token_text, exact=True),
                page.get_by_role("link", name=token_text, exact=True),
                page.get_by_text(token_text, exact=True),
                page.get_by_role("button", name=token_text),
                page.get_by_role("link", name=token_text),
                page.get_by_text(token_text),
            ]
            for locator in candidates:
                try:
                    if await locator.count() <= 0:
                        continue
                    await locator.first.click(timeout=1_800)
                    await page.wait_for_timeout(450)
                    if await self._is_search_surface_active():
                        return True
                except Exception:
                    continue
        for shortcut in ("Control+K", "/"):
            try:
                await page.keyboard.press(shortcut)
                await page.wait_for_timeout(350)
                if await self._is_search_surface_active():
                    return True
            except Exception:
                continue
        return False

    async def _is_search_surface_active(self) -> bool:
        if self._page is None:
            return False
        page = self._page
        try:
            searchbox = page.get_by_role("searchbox")
            if await searchbox.count() > 0:
                return True
        except Exception:
            pass
        for token in list(_SEARCH_TOKENS)[:8]:
            token_text = str(token).strip()
            if not token_text:
                continue
            try:
                if await page.get_by_placeholder(token_text).count() > 0:
                    return True
            except Exception:
                pass
            try:
                if await page.get_by_label(token_text).count() > 0:
                    return True
            except Exception:
                pass
        lowered_url = str(page.url or "").lower()
        return "#search" in lowered_url or "/search" in lowered_url

    async def _fill_search_input_and_submit(self, query: str) -> tuple[bool, dict[str, str]]:
        if self._page is None:
            return False, {"error": "page_not_ready", "url": ""}
        page = self._page
        previous_url = str(page.url or "")
        try:
            searchbox = page.get_by_role("searchbox")
            if await searchbox.count() > 0:
                locator = searchbox.first
                await locator.click(timeout=2_000)
                await locator.fill(query, timeout=3_000)
                await locator.press("Enter", timeout=2_000)
                await page.wait_for_timeout(1_500)
                return True, {"url": str(page.url or "")}
        except Exception:
            pass
        # Heuristic fallback: attempt placeholder/label-based input discovery.
        for token in list(_SEARCH_TOKENS)[:8]:
            token_text = str(token).strip()
            if not token_text:
                continue
            locators = []
            try:
                locators.append(page.get_by_placeholder(token_text))
            except Exception:
                pass
            try:
                locators.append(page.get_by_label(token_text))
            except Exception:
                pass
            for locator in locators:
                try:
                    if await locator.count() <= 0:
                        continue
                    field = locator.first
                    await field.click(timeout=2_000)
                    await field.fill(query, timeout=3_000)
                    await field.press("Enter", timeout=2_000)
                    await page.wait_for_timeout(1_500)
                    return True, {"url": str(page.url or "")}
                except Exception:
                    continue

        try:
            await page.keyboard.type(query, delay=22)
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(1_200)
            if str(page.url or "") != previous_url:
                return True, {"url": str(page.url or "")}
        except Exception:
            pass

        if str(page.url or "") != previous_url:
            return True, {"url": str(page.url or "")}
        return False, {"error": "search_input_not_found", "url": str(page.url or "")}

    async def _navigate_site_search_candidate(self, query: str) -> tuple[bool, dict[str, str]]:
        if self._page is None:
            return False, {"error": "page_not_ready", "url": ""}
        page = self._page
        parsed = urlparse(str(page.url or ""))
        if not parsed.scheme or not parsed.netloc:
            return False, {"error": "invalid_current_url", "url": str(page.url or "")}
        origin = f"{parsed.scheme}://{parsed.netloc}"
        encoded = quote_plus(query)
        candidates = [
            f"{origin}/search/?q={encoded}",
            f"{origin}/search?q={encoded}",
            f"{origin}/?q={encoded}",
            f"{origin}/?s={encoded}",
        ]
        seen: set[str] = set()
        for url in candidates:
            if url in seen:
                continue
            seen.add(url)
            try:
                await self._page_goto_compat(
                    page,
                    url,
                    wait_until="domcontentloaded",
                    timeout_ms=90_000,
                )
                await page.wait_for_timeout(1_200)
                current_url = str(page.url or "")
                if current_url != origin and current_url != str(self._page.url or ""):
                    return True, {"url": current_url}
                lowered = current_url.lower()
                if "/search" in lowered or "q=" in lowered or "s=" in lowered:
                    return True, {"url": current_url}
            except Exception:
                continue
        return False, {"error": "site_search_url_failed", "url": str(page.url or "")}

    async def _navigate_via_external_site_search(self, query: str) -> tuple[bool, dict[str, str]]:
        if self._page is None:
            return False, {"error": "page_not_ready", "url": ""}
        page = self._page
        current = urlparse(str(page.url or ""))
        target_host = current.netloc.lower().replace("www.", "")
        if not target_host:
            return False, {"error": "missing_target_host", "url": str(page.url or "")}
        search_url = f"https://duckduckgo.com/?q={quote_plus(f'site:{target_host} {query}')}"
        try:
            await self._page_goto_compat(
                page,
                search_url,
                wait_until="domcontentloaded",
                timeout_ms=90_000,
            )
            await page.wait_for_timeout(1_600)
            candidate = await page.evaluate(
                """
({ targetHost }) => {
  const normalizeHost = (value) => String(value || '').toLowerCase().replace(/^www\\./, '');
  const anchors = Array.from(document.getElementsByTagName('a')).slice(0, 900);
  for (const anchor of anchors) {
    const raw = String(anchor.getAttribute('href') || '');
    if (!raw) continue;
    let href = raw;
    try {
      if (href.includes('uddg=')) {
        const query = href.includes('?') ? href.split('?')[1] : href;
        const params = new URLSearchParams(query);
        const decoded = params.get('uddg');
        if (decoded) href = decodeURIComponent(decoded);
      }
      if (href.startsWith('/l/?')) {
        const params = new URLSearchParams(href.split('?')[1] || '');
        const decoded = params.get('uddg');
        if (decoded) href = decodeURIComponent(decoded);
      }
      const url = new URL(href, window.location.origin);
      const host = normalizeHost(url.host);
      if (host.includes(targetHost)) {
        return url.href;
      }
    } catch {
      continue;
    }
  }
  return '';
}
                """,
                {"targetHost": target_host},
            )
        except Exception:
            return False, {"error": "external_search_failed", "url": str(page.url or "")}

        target_url = self._sanitize_url(str(candidate or ""))
        if not target_url:
            return False, {"error": "external_search_no_match", "url": str(page.url or "")}
        try:
            await self._page_goto_compat(
                page,
                target_url,
                wait_until="domcontentloaded",
                timeout_ms=90_000,
            )
            await page.wait_for_timeout(1_000)
            return True, {"url": str(page.url or "")}
        except Exception:
            return False, {"error": "external_target_navigation_failed", "url": str(page.url or "")}

    async def _dismiss_overlay(self, text: str, candidates: list[str]) -> tuple[bool, str]:
        if self._page is None:
            return False, "page_not_ready"
        options: list[str] = []
        if text:
            options.append(text)
        options.extend(candidates)
        if not options:
            try:
                snapshot = await self._collect_page_snapshot()
                raw_actions = snapshot.get("actions")
                if isinstance(raw_actions, list):
                    options.extend(
                        value
                        for value in (str(item).strip() for item in raw_actions)
                        if value and self._has_hint_token(value, _DISMISS_TOKENS)
                    )
            except Exception:
                pass
        deduped: list[str] = []
        seen: set[str] = set()
        for value in options:
            key = value.casefold()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(value)
        for value in deduped[:6]:
            try:
                await self._page.get_by_text(value).first.click(timeout=1_800)
                await self._page.wait_for_timeout(300)
                return True, ""
            except Exception:
                continue
        try:
            await self._page.keyboard.press("Escape")
            await self._page.wait_for_timeout(250)
            return True, ""
        except Exception:
            pass
        try:
            # Avoid brittle DOM selector probing here. Use explicit text clicks and Escape only.
            _ = 1
        except Exception:
            pass
        return False, "dismiss_target_not_found"

    @staticmethod
    def _error_suggests_overlay(error: str) -> bool:
        lowered = str(error or "").lower()
        return any(
            token in lowered
            for token in ("intercepts pointer events", "overlay", "modal", "popup")
        )

    async def _execute_simple_heuristic(
        self,
        instruction: str,
        context: ExecutionContext,
    ) -> dict[str, Any]:
        instruction_lower = instruction.lower()

        if "navigate" in instruction_lower or "go to" in instruction_lower or "open" in instruction_lower:
            url_match = re.search(r"https?://[^\s]+", instruction)
            if url_match:
                url = self._sanitize_url(url_match.group())
                result = await self._execute_capability(
                    Capability.WEB_NAVIGATE,
                    {"url": url},
                    context,
                )
                return {"action_type": "navigate", "url": url, "success": result.success, "error": result.error}

        if "click" in instruction_lower:
            element_desc = instruction_lower.replace("click", "").strip()
            if not element_desc:
                return {"action_type": "click", "success": False, "error": "No element specified"}
            result = await self._execute_capability(
                Capability.WEB_CLICK,
                {"text": element_desc},
                context,
            )
            return {
                "action_type": "click",
                "element": element_desc,
                "success": result.success,
                "error": result.error,
            }

        if "type" in instruction_lower or "enter" in instruction_lower:
            quoted = re.findall(r'"([^"]+)"', instruction)
            text = quoted[0] if quoted else instruction.split("type")[-1].strip() if "type" in instruction_lower else ""
            if text and self._page:
                try:
                    await self._page.keyboard.type(text)
                    return {"action_type": "type", "success": True, "typed": text[:50]}
                except Exception as exc:  # noqa: BLE001
                    return {"action_type": "type", "success": False, "error": str(exc)}
            return {"action_type": "type", "success": False, "error": "Could not determine text to type"}

        return {"action_type": "unknown", "success": False, "error": "Unknown instruction"}

    @staticmethod
    def _extract_first_json_object(text: str) -> dict[str, Any] | None:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start < 0 or end <= start:
            return None
        try:
            payload = json.loads(text[start:end])
        except json.JSONDecodeError:
            return None
        return payload if isinstance(payload, dict) else None

    @staticmethod
    def _sanitize_url(value: str) -> str:
        cleaned = (value or "").strip().strip("'\"")
        cleaned = re.sub(r"[\)\]\}\.,;:!\?]+$", "", cleaned)
        if cleaned.lower().startswith(("http://", "https://")):
            return cleaned
        return ""

    def _capability_to_nl(self, capability: Capability, parameters: dict[str, Any]) -> str | None:
        """Convert capability call to natural language instruction."""
        if capability == Capability.WEB_AGENT:
            instruction = parameters.get("instruction")
            return str(instruction).strip() if instruction is not None else None
        if capability == Capability.WEB_CLICK:
            selector = parameters.get("selector") or parameters.get("text") or ""
            return f"Click the element: {selector}"
        if capability == Capability.WEB_FILL:
            selector = parameters.get("selector") or ""
            return f"Type into the field: {selector}"
        if capability == Capability.WEB_NAVIGATE:
            url = parameters.get("url") or ""
            return f"Go to {url}"
        return None

    async def _agent(
        self,
        params: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        blocked = self._scoped_execution_failure(Capability.WEB_AGENT, context)
        if blocked is not None:
            return blocked
        instruction = str(params.get("instruction") or "").strip()
        if not instruction:
            return CapabilityResult.fail(
                "instruction_required_for_web_agent",
                data={
                    "error_code": "instruction_required_for_web_agent",
                    "reason": "web.agent requires a non-empty instruction",
                },
            )

        if not await self._ensure_page_ready():
            return CapabilityResult.fail("Browser page not initialized")

        max_steps_default, max_runtime_default = self._resolve_safety_limits(context)
        max_steps = max_steps_default
        max_runtime_sec = max_runtime_default
        try:
            if params.get("max_steps") is not None:
                max_steps = max(1, min(max_steps_default, int(params.get("max_steps") or max_steps_default)))
        except (TypeError, ValueError):
            max_steps = max_steps_default
        try:
            if params.get("max_runtime_sec") is not None:
                max_runtime_sec = max(
                    1.0,
                    min(max_runtime_default, float(params.get("max_runtime_sec") or max_runtime_default)),
                )
        except (TypeError, ValueError):
            max_runtime_sec = max_runtime_default

        deadline = time.monotonic() + max_runtime_sec
        action_history: list[dict[str, Any]] = []
        blocked_actions: set[str] = set()
        blocked_click_targets: set[str] = set()
        recent_errors: list[str] = []
        loop_fingerprint_window: deque[str] = deque(maxlen=14)
        lessons = self._load_runtime_lessons(instruction)

        initial_url = str(self._page.url or "") if self._page is not None else ""
        latest_reason = "web_agent_started"
        previous_url = initial_url
        stale_url_cycles = 0
        final_snapshot: dict[str, Any] = {"url": initial_url}
        instruction_lower = instruction.casefold()
        requires_structured_result = any(
            token in instruction_lower
            for token in (
                "json",
                "extract",
                "collect",
                "offers",
                "schema",
                "structured",
                "استخراج",
                "ساختار",
                "قیمت",
            )
        )
        navigation_intent = any(
            token in instruction_lower
            for token in (
                "navigate",
                "open",
                "go to",
                "search",
                "find",
                "locate",
                "برو",
                "باز",
                "جستجو",
                "پیدا",
            )
        )
        focus_tokens = self._instruction_tokens(self._derive_query_from_instruction(instruction))

        bootstrap = await self._bootstrap_from_instruction(instruction, context)
        if isinstance(bootstrap, dict):
            bootstrap_success = bool(bootstrap.get("success"))
            action_history.append(
                {
                    "action": str(bootstrap.get("action") or "navigate"),
                    "success": bootstrap_success,
                    "error": str(bootstrap.get("error") or ""),
                    "url": str(bootstrap.get("url") or ""),
                },
            )
            latest_reason = "bootstrap_navigation" if bootstrap_success else "bootstrap_navigation_failed"
            if bootstrap_success:
                previous_url = str(bootstrap.get("url") or previous_url)
            else:
                self._learn_from_step(
                    action_history=action_history,
                    action_name="navigate",
                    action_plan={"action": "navigate", "parameters": {"url": str(bootstrap.get("url") or "")}},
                    execution={"success": False, "error": str(bootstrap.get("error") or "")},
                    blocked_actions=blocked_actions,
                    blocked_click_targets=blocked_click_targets,
                    recent_errors=recent_errors,
                )

        for step_index in range(max_steps):
            if time.monotonic() >= deadline:
                latest_reason = "web_agent_runtime_timeout"
                break

            snapshot = await self._collect_page_snapshot()
            final_snapshot = snapshot
            if snapshot.get("error"):
                latest_reason = str(snapshot.get("error") or "snapshot_failed")
                wait_execution = await self._execute_llm_action(
                    {"action": "wait", "parameters": {"timeout": 1000}},
                    context,
                )
                action_history.append(
                    {
                        "action": "wait",
                        "success": bool(wait_execution.get("success")),
                        "error": str(wait_execution.get("error") or latest_reason),
                    },
                )
                self._learn_from_step(
                    action_history=action_history,
                    action_name="wait",
                    action_plan={"action": "wait", "parameters": {"timeout": 1000}},
                    execution=wait_execution,
                    blocked_actions=blocked_actions,
                    blocked_click_targets=blocked_click_targets,
                    recent_errors=recent_errors,
                )
                continue

            current_url = str(snapshot.get("url") or "")
            if current_url and current_url == previous_url:
                stale_url_cycles += 1
            elif current_url:
                stale_url_cycles = 0
                previous_url = current_url

            visual_context = await self._collect_visual_context(
                instruction=instruction,
                action_history=action_history,
            )
            extraction = await self._extract_structured_result_with_llm(
                instruction=instruction,
                snapshot=snapshot,
                action_history=action_history,
                lessons=lessons,
                visual_context=visual_context,
            )
            extraction_result = extraction.get("result")
            if bool(extraction.get("complete")) and self._is_meaningful_result(extraction_result):
                result_payload = extraction_result if isinstance(extraction_result, dict) else {"result": extraction_result}
                result_payload.update(
                    {
                        "action_type": "web_agent",
                        "history": action_history[-24:],
                        "current_url": str(snapshot.get("url") or ""),
                        "reason": str(extraction.get("reason") or "structured_result_ready"),
                        "lessons_used": lessons,
                        "step_index": step_index,
                    },
                )
                self._save_runtime_lesson(
                    instruction=instruction,
                    success=True,
                    history=action_history,
                    reason=str(extraction.get("reason") or "structured_result_ready"),
                    final_url=str(snapshot.get("url") or ""),
                )
                return CapabilityResult.ok(result_payload)

            action_plan_raw = await self._decide_next_action_with_brain(
                instruction=instruction,
                snapshot=snapshot,
                action_history=action_history,
                extraction_reason=str(extraction.get("reason") or "not_ready"),
                lessons=lessons,
                visual_context=visual_context,
                blocked_actions=blocked_actions,
                blocked_click_targets=blocked_click_targets,
                recent_errors=recent_errors,
            )
            if not self._is_plausible_action_plan(action_plan_raw):
                action_plan_raw = {
                    "action": "scroll",
                    "parameters": {"direction": "down", "amount": 1200},
                    "reason": "invalid_action_plan_fallback",
                }
            action_plan = self._coerce_action_plan(
                action_plan_raw,
                snapshot,
                instruction=instruction,
                blocked_actions=blocked_actions,
                blocked_click_targets=blocked_click_targets,
            )
            action_name = self._normalize_action_name(str(action_plan.get("action") or ""))
            loop_fingerprint = self._build_web_agent_loop_fingerprint(
                snapshot=snapshot,
                action_history=action_history,
            )
            loop_fingerprint_window.append(loop_fingerprint)
            loop_guard_triggered = self._is_product_lookup_intent(
                instruction,
            ) and self._is_loop_guard_triggered(
                fingerprint_window=loop_fingerprint_window,
                fingerprint=loop_fingerprint,
                action_history=action_history,
            )

            if loop_guard_triggered:
                if self._is_product_lookup_intent(instruction) and "navigate" not in blocked_actions:
                    forced_product_link = self._recovery_navigate_from_links(
                        snapshot,
                        instruction,
                        action_history=action_history,
                    )
                    if isinstance(forced_product_link, dict):
                        forced_product_link = dict(forced_product_link)
                        forced_product_link["reason"] = "loop_guard_force_product_link"
                        action_plan = forced_product_link
                        action_name = self._normalize_action_name(str(action_plan.get("action") or ""))
                forced_query = self._derive_query_from_instruction(instruction)
                if action_name not in {"navigate", "search_query"} and (
                    forced_query
                    and "search_query" not in blocked_actions
                    and self._snapshot_has_search_capability(snapshot)
                ):
                    action_plan = {
                        "action": "search_query",
                        "parameters": {"query": forced_query},
                        "reason": "loop_guard_force_search_query",
                    }
                    action_name = "search_query"
                elif action_name not in {"navigate", "search_query"} and forced_query and "navigate" not in blocked_actions:
                    search_url = self._build_site_search_url(
                        str(snapshot.get("url") or ""),
                        forced_query,
                    )
                    if search_url:
                        action_plan = {
                            "action": "navigate",
                            "parameters": {"url": search_url, "timeout": 90_000},
                            "reason": "loop_guard_force_search_url",
                        }
                        action_name = "navigate"

            if self._should_force_search(
                action_name=action_name,
                action_history=action_history,
                snapshot=snapshot,
                stale_url_cycles=stale_url_cycles,
            ):
                forced_query = self._derive_query_from_instruction(instruction)
                if forced_query:
                    action_plan = {
                        "action": "search_query",
                        "parameters": {"query": forced_query},
                        "reason": "force_search_after_stale_progress",
                    }
                    action_name = "search_query"

            if action_name in {"done", "stop"}:
                latest_reason = "agent_requested_stop"
                break

            execution = await self._execute_llm_action(action_plan, context)
            execution_success = bool(execution.get("success"))
            after_snapshot = await self._collect_page_snapshot()
            execution_error = str(execution.get("error") or "")
            strict_product_mismatch = False
            if not after_snapshot.get("error"):
                final_snapshot = after_snapshot
                after_url = str(after_snapshot.get("url") or "")
                if execution_success and self._is_auth_redirect_url(after_url):
                    execution_success = False
                    execution_error = "auth_redirect_detected"
                    execution["success"] = False
                    execution["error"] = execution_error
                    stale_url_cycles = max(stale_url_cycles, 1)
                if execution_success and str(action_plan.get("reason") or "") == "deterministic_link_follow_scored":
                    product_verdict = self._product_match_verdict(
                        instruction=instruction,
                        snapshot=after_snapshot,
                        require_product_page=False,
                    )
                    if bool(product_verdict.get("on_product_page")) and not bool(product_verdict.get("match")):
                        strict_product_mismatch = True
                        execution_success = False
                        execution_error = f"target_product_mismatch:{product_verdict.get('reason')}"
                        execution["success"] = False
                        execution["error"] = execution_error
                        execution["product_match"] = product_verdict
                        stale_url_cycles = max(stale_url_cycles, 1)

            action_record: dict[str, Any] = {
                "action": action_name,
                "success": execution_success,
                "error": execution_error,
                "url": str(execution.get("url") or ""),
                "reason": str(action_plan.get("reason") or ""),
            }
            if isinstance(execution.get("product_match"), dict):
                action_record["product_match"] = execution["product_match"]
            action_history.append(action_record)
            self._learn_from_step(
                action_history=action_history,
                action_name=action_name,
                action_plan=action_plan,
                execution=execution,
                blocked_actions=blocked_actions,
                blocked_click_targets=blocked_click_targets,
                recent_errors=recent_errors,
            )
            latest_reason = execution_error or str(action_plan.get("reason") or "action_executed")

            if not after_snapshot.get("error") and not strict_product_mismatch:
                drift = await self._assess_navigation_drift(
                    instruction=instruction,
                    before_snapshot=snapshot,
                    after_snapshot=after_snapshot,
                    action_plan=action_plan,
                    action_history=action_history,
                    recent_errors=recent_errors,
                    visual_context=visual_context,
                )
                if bool(drift.get("is_drift")):
                    recovery_plan_raw = self._build_recovery_action_from_drift(
                        drift=drift,
                        instruction=instruction,
                        snapshot=after_snapshot,
                        action_history=action_history,
                        blocked_actions=blocked_actions,
                        blocked_click_targets=blocked_click_targets,
                    )
                    if isinstance(recovery_plan_raw, dict):
                        recovery_plan = self._coerce_action_plan(
                            recovery_plan_raw,
                            after_snapshot,
                            instruction=instruction,
                            blocked_actions=blocked_actions,
                            blocked_click_targets=blocked_click_targets,
                        )
                        recovery_name = self._normalize_action_name(str(recovery_plan.get("action") or ""))
                        recovery_exec = await self._execute_llm_action(recovery_plan, context)
                        action_history.append(
                            {
                                "action": recovery_name,
                                "success": bool(recovery_exec.get("success")),
                                "error": str(recovery_exec.get("error") or ""),
                                "url": str(recovery_exec.get("url") or ""),
                                "reason": str(recovery_plan.get("reason") or "recovery"),
                            },
                        )
                        self._learn_from_step(
                            action_history=action_history,
                            action_name=recovery_name,
                            action_plan=recovery_plan,
                            execution=recovery_exec,
                            blocked_actions=blocked_actions,
                            blocked_click_targets=blocked_click_targets,
                            recent_errors=recent_errors,
                        )

            effective_url = str((final_snapshot.get("url") if isinstance(final_snapshot, dict) else "") or "")
            effective_title = str((final_snapshot.get("title") if isinstance(final_snapshot, dict) else "") or "")
            effective_text = str((final_snapshot.get("text") if isinstance(final_snapshot, dict) else "") or "")
            candidate_tokens = self._instruction_tokens(f"{effective_url} {effective_title} {effective_text[:500]}")
            overlap = len(focus_tokens & candidate_tokens) if focus_tokens else 0
            product_verdict_for_success = self._product_match_verdict(
                instruction=instruction,
                snapshot=final_snapshot if isinstance(final_snapshot, dict) else {},
                require_product_page=True,
            )
            allow_navigation_completion = (not requires_structured_result) or (
                self._is_product_lookup_intent(instruction)
                and bool(product_verdict_for_success.get("match"))
                and bool(product_verdict_for_success.get("on_product_page"))
            )
            if (
                navigation_intent
                and allow_navigation_completion
                and execution_success
                and effective_url
                and effective_url != "about:blank"
                and (not initial_url or effective_url != initial_url)
                and (not focus_tokens or overlap > 0)
                and bool(product_verdict_for_success.get("match"))
            ):
                payload = {
                    "action_type": "web_agent",
                    "history": action_history[-24:],
                    "current_url": effective_url,
                    "page_title": effective_title,
                    "reason": str(action_plan.get("reason") or "navigation_progress"),
                    "lessons_used": lessons,
                    "step_index": step_index,
                    "product_match": product_verdict_for_success,
                }
                self._save_runtime_lesson(
                    instruction=instruction,
                    success=True,
                    history=action_history,
                    reason=str(payload.get("reason") or "navigation_progress"),
                    final_url=effective_url,
                )
                return CapabilityResult.ok(payload)

        final_url = str((final_snapshot.get("url") if isinstance(final_snapshot, dict) else "") or "")
        if not final_url and self._page is not None:
            final_url = str(self._page.url or "")
        failure_payload = {
            "action_type": "web_agent",
            "success": False,
            "error_code": "web_agent_no_progress",
            "reason": latest_reason or "web_agent_no_progress",
            "history": action_history[-24:],
            "current_url": final_url,
            "lessons_used": lessons,
            "attempted_actions": len(action_history),
        }
        self._save_runtime_lesson(
            instruction=instruction,
            success=False,
            history=action_history,
            reason=str(failure_payload.get("reason") or "web_agent_no_progress"),
            final_url=final_url,
        )
        return CapabilityResult.fail("web_agent_no_progress", data=failure_payload)

    async def _navigate(self, params: dict[str, Any], context: ExecutionContext) -> CapabilityResult:
        url = params.get("url")
        if not url:
            return CapabilityResult.fail("URL required")
        target_url = str(url).strip()
        ssrf = SSRFGuard.evaluate(target_url)
        if not ssrf.allowed:
            return CapabilityResult.fail(
                ssrf.reason,
                data={
                    "safety_decision": "block",
                    "error_code": "runtime_destination_blocked",
                    "canonical_url": ssrf.canonical_url,
                    "canonical_host": ssrf.canonical_host,
                },
            )
        if ssrf.canonical_url:
            target_url = ssrf.canonical_url

        wait_until = str(params.get("wait_until", "domcontentloaded")).strip().lower()
        if wait_until not in {"domcontentloaded", "load", "networkidle", "commit"}:
            wait_until = "domcontentloaded"

        timeout: int | None = None
        try:
            timeout_seconds = int(getattr(context, "timeout", 0) or 0)
        except (TypeError, ValueError):
            timeout_seconds = 0
        if timeout_seconds > 0:
            timeout = timeout_seconds * 1000

        if not await self._ensure_page_ready():
            return CapabilityResult.fail("Browser page not initialized")
        try:
            response = await self._page_goto_compat(
                self._page,
                target_url,
                wait_until=wait_until,
                timeout_ms=timeout,
            )
            self._record_navigation(str(self._page.url or ""))
            title = await self._page.title()
            status = int(response.status) if response is not None else None
            if status in {403, 429}:
                tier = max(1, int(getattr(context, "retry_count", 0)) + 1)
                rotated = await self._rotate_user_agent(tier=tier)
                try:
                    await EventEmitter.emit(
                        EventType.AGENT_ERROR,
                        {
                            "severity": "error",
                            "code": "anti_bot_detected",
                            "message": "Anti-bot / rate limiting detected during navigation",
                            "context": {
                                "url": str(self._page.url),
                                "status": status,
                                "tier": tier,
                                "rotated_user_agent": rotated,
                            },
                        },
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("anti_bot_detected event skipped", error=str(exc))
                return CapabilityResult.fail(
                    f"anti_bot_status_{status}",
                    data={
                        "anti_bot_detected": True,
                        "status": status,
                        "url": str(self._page.url),
                        "title": title,
                        "tier": tier,
                        "rotated_user_agent": rotated,
                    },
                )
            return CapabilityResult.ok({"url": self._page.url, "title": title, "status": status})
        except Exception as exc:  # noqa: BLE001
            message = str(exc)
            fallback_url = self._derive_www_fallback_url(target_url)
            if fallback_url and self._is_navigate_connection_error(message):
                try:
                    response = await self._page_goto_compat(
                        self._page,
                        fallback_url,
                        wait_until=wait_until,
                        timeout_ms=timeout,
                    )
                    self._record_navigation(str(self._page.url or ""))
                    title = await self._page.title()
                    status = int(response.status) if response is not None else None
                    return CapabilityResult.ok(
                        {
                            "url": self._page.url,
                            "title": title,
                            "status": status,
                            "fallback_used": True,
                            "fallback_from": target_url,
                            "fallback_to": fallback_url,
                        },
                    )
                except Exception as fallback_exc:  # noqa: BLE001
                    logger.debug(
                        "Navigate fallback failed",
                        original_url=target_url,
                        fallback_url=fallback_url,
                        error=str(fallback_exc),
                    )
            if "Target page, context or browser has been closed" in message:
                return CapabilityResult.fail("navigation_failed_page_closed")
            return CapabilityResult.fail(message)

    async def _click(self, params: dict[str, Any], context: ExecutionContext | None = None) -> CapabilityResult:
        selector = params.get("selector")
        text = params.get("text")
        uiref_id = params.get("uiref_id")
        timeout = params.get("timeout", 5000)

        if uiref_id:
            resolved = await self._resolve_uiref(uiref_id, timeout)
            if not resolved.success:
                return CapabilityResult.fail(
                    f"Failed to resolve UIRef: {uiref_id}",
                    data=resolved.data,
                )
            element = resolved.data.get("element")
            if isinstance(element, dict) and element.get("type") == "coordinates":
                try:
                    await self._page.mouse.click(element["x"], element["y"])
                except Exception:
                    return CapabilityResult.fail("Click outcome unknown; manual review required", data={"safety_decision": "block", "error_code": "click_outcome_unknown", "effect_unknown": True})
                return CapabilityResult.ok({"clicked": uiref_id})
            blocked = await self._preflight_click_locator(element, context)
            if blocked is not None:
                return blocked
            try:
                await self._click_with_navigation_observation(element, timeout=timeout)
            except Exception:
                return CapabilityResult.fail("Click outcome unknown; manual review required", data={"safety_decision": "block", "error_code": "click_outcome_unknown", "effect_unknown": True})
            return CapabilityResult.ok({"clicked": uiref_id})

        # Selector-based operations are intentionally not supported in core runtime.
        # If a caller provides `selector`, treat it as a semantic/text target.
        if selector and not text:
            text = selector
        if text:
            target = str(text).strip()
            if not target:
                return CapabilityResult.fail("selector or text required")

            locators = [
                self._page.get_by_role("button", name=target, exact=True),
                self._page.get_by_role("link", name=target, exact=True),
                self._page.get_by_text(target, exact=True),
                self._page.get_by_role("button", name=target),
                self._page.get_by_role("link", name=target),
                self._page.get_by_text(target),
            ]
            for locator in locators:
                try:
                    if await locator.count() <= 0:
                        continue
                    element = locator.first
                except Exception:
                    # No click has been sent yet; another locator may be tried.
                    continue
                try:
                    blocked = await self._preflight_click_locator(element, context)
                except Exception:
                    return CapabilityResult.fail(
                        "Unable to validate click destination",
                        data={"safety_decision": "block", "error_code": "runtime_destination_unverified"},
                    )
                if blocked is not None:
                    return blocked
                try:
                    await self._click_with_navigation_observation(element, timeout=timeout)
                except Exception:
                    # A click can commit before an acknowledgement or timeout.
                    # Never click another locator or repeat on uncertain effects.
                    return CapabilityResult.fail(
                        "Click outcome unknown; manual review required",
                        data={"safety_decision": "block", "error_code": "click_outcome_unknown", "effect_unknown": True},
                    )
                return CapabilityResult.ok({"clicked": target})
            return CapabilityResult.fail(f"text not clickable: {target}")
        return CapabilityResult.fail("selector or text required")

    async def _preflight_click_locator(self, locator: Any, context: ExecutionContext | None) -> CapabilityResult | None:
        if context is None:
            return None
        # Static DOM query only; no page-provided code or model-generated script.
        if hasattr(locator, "evaluate"):
            href = await locator.evaluate("(element) => element.closest('a[href]')?.href ?? null")
        elif hasattr(locator, "get_attribute"):
            href = await locator.get_attribute("href")
        else:
            href = None
        if not href:
            return None
        absolute = urljoin(str(getattr(self._page, "url", "") or ""), str(href))
        return self._destination_policy_failure(absolute, Capability.WEB_CLICK, context)

    async def _click_with_navigation_observation(self, locator: Any, *, timeout: int = 5000) -> None:
        """Perform exactly one click; a missing navigation event never triggers a retry."""
        await locator.click(timeout=timeout)
        if self._page is not None:
            self._record_navigation(str(self._page.url or ""))

    async def _fill(self, params: dict[str, Any]) -> CapabilityResult:
        if self._form_filler and isinstance(params.get("form_data"), dict):
            return await self._form_filler.fill_form(params["form_data"], params.get("context"))

        selector = params.get("selector")
        value = params.get("value", "")
        uiref_id = params.get("uiref_id")
        if not selector:
            if not uiref_id:
                return CapabilityResult.fail("selector or uiref_id required")
            resolved = await self._resolve_uiref(uiref_id, params.get("timeout", 5000))
            if not resolved.success:
                return CapabilityResult.fail(
                    f"Failed to resolve UIRef: {uiref_id}",
                    data=resolved.data,
                )
            element = resolved.data.get("element")
            if isinstance(element, dict):
                return CapabilityResult.fail("UIRef resolved to coordinates; cannot fill")
            await element.fill(str(value))
            return CapabilityResult.ok({"filled": uiref_id, "value": value})

        target = str(selector).strip()
        if not target:
            return CapabilityResult.fail("selector or uiref_id required")
        candidates = [
            self._page.get_by_label(target, exact=True),
            self._page.get_by_placeholder(target, exact=True),
            self._page.get_by_role("textbox", name=target, exact=True),
            self._page.get_by_label(target),
            self._page.get_by_placeholder(target),
            self._page.get_by_role("textbox", name=target),
        ]
        last_error = ""
        for locator in candidates:
            try:
                if await locator.count() <= 0:
                    continue
                field = locator.first
                await field.click(timeout=params.get("timeout", 5000))
                await field.fill(str(value))
                return CapabilityResult.ok({"filled": target, "value": value})
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                continue
        return CapabilityResult.fail(last_error or f"field not found: {target}")

    async def _select(self, params: dict[str, Any]) -> CapabilityResult:
        selector = params.get("selector")
        value = params.get("value")
        uiref_id = params.get("uiref_id")
        if not selector or value is None:
            if not uiref_id or value is None:
                return CapabilityResult.fail("selector or uiref_id and value required")
            resolved = await self._resolve_uiref(uiref_id, params.get("timeout", 5000))
            if not resolved.success:
                return CapabilityResult.fail(
                    f"Failed to resolve UIRef: {uiref_id}",
                    data=resolved.data,
                )
            element = resolved.data.get("element")
            if isinstance(element, dict):
                return CapabilityResult.fail("UIRef resolved to coordinates; cannot select")
            await element.select_option(value)
            return CapabilityResult.ok({"selected": value})

        target = str(selector).strip()
        if not target:
            return CapabilityResult.fail("selector or uiref_id and value required")
        candidates = [
            self._page.get_by_role("combobox", name=target, exact=True),
            self._page.get_by_label(target, exact=True),
            self._page.get_by_role("combobox", name=target),
            self._page.get_by_label(target),
        ]
        last_error = ""
        for locator in candidates:
            try:
                if await locator.count() <= 0:
                    continue
                combo = locator.first
                await combo.select_option(value)
                return CapabilityResult.ok({"selected": value})
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                continue
        return CapabilityResult.fail(last_error or f"select not found: {target}")

    async def _extract(self, params: dict[str, Any]) -> CapabilityResult:
        mode = str(params.get("mode") or "").strip().lower()
        if mode in {"title", "page_title"}:
            try:
                title = await self._page.title()
            except Exception as exc:  # noqa: BLE001
                return CapabilityResult.fail(str(exc))
            return CapabilityResult.ok({"title": str(title or "")})
        from aria.plugins.controlled_read_only import extract_registered_read_only

        registered = await extract_registered_read_only(self._page, mode)
        if registered is not None:
            return registered

        target = str(params.get("selector") or params.get("text") or "").strip()
        if not target:
            # Fall back to full-page text without relying on DOM selectors.
            try:
                text = await self._page.evaluate(
                    "() => (document.body ? (document.body.innerText || '') : '')",
                )
            except Exception as exc:  # noqa: BLE001
                return CapabilityResult.fail(str(exc))
            return CapabilityResult.ok({"text": str(text or "")})

        candidates = [
            self._page.get_by_text(target, exact=True),
            self._page.get_by_text(target),
        ]
        last_error = ""
        for locator in candidates:
            try:
                if await locator.count() <= 0:
                    continue
                text = await locator.first.inner_text()
                return CapabilityResult.ok({"text": text})
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                continue
        return CapabilityResult.fail(last_error or f"extract target not found: {target}")

    async def _screenshot(self, params: dict[str, Any]) -> CapabilityResult:
        if self._eye is None:
            self._eye = await get_eye()
        full_page = params.get("full_page", False)
        screenshot = await self._eye.screenshot_service.capture_browser(full_page=full_page)
        return CapabilityResult.ok(
            {"screenshot_ref": screenshot.ref},
            screenshot_ref=screenshot.ref,
        )

    async def _scroll(self, params: dict[str, Any]) -> CapabilityResult:
        direction = params.get("direction", "down")
        amount = params.get("amount", 300)
        before = None
        after = None
        try:
            before = await self._page.evaluate("() => window.scrollY")
        except Exception:  # noqa: BLE001
            before = None
        if direction == "down":
            await self._page.evaluate("(value) => window.scrollBy(0, value)", amount)
        elif direction == "up":
            await self._page.evaluate("(value) => window.scrollBy(0, -value)", amount)
        try:
            after = await self._page.evaluate("() => window.scrollY")
        except Exception:  # noqa: BLE001
            after = None
        return CapabilityResult.ok(
            {
                "scrolled": direction,
                "amount": amount,
                "scroll_y_before": before,
                "scroll_y_after": after,
            },
        )

    async def _wait(self, params: dict[str, Any]) -> CapabilityResult:
        target = str(params.get("selector") or params.get("text") or "").strip()
        timeout = params.get("timeout", 5000)
        if target:
            # Wait for a visible element by semantic text matching.
            locators = [
                self._page.get_by_text(target, exact=True),
                self._page.get_by_text(target),
            ]
            last_error = ""
            for locator in locators:
                try:
                    if await locator.count() <= 0:
                        continue
                    await locator.first.wait_for(timeout=timeout, state="visible")
                    return CapabilityResult.ok({"waited_for": target})
                except Exception as exc:  # noqa: BLE001
                    last_error = str(exc)
                    continue
            return CapabilityResult.fail(last_error or f"wait target not found: {target}")
        await asyncio.sleep(timeout / 1000)
        return CapabilityResult.ok({"waited_ms": timeout})

    async def _upload(self, params: dict[str, Any]) -> CapabilityResult:
        selector = params.get("selector")
        file_path = params.get("file_path")
        uiref_id = params.get("uiref_id")
        normalized_path = str(file_path or "").strip()
        if not normalized_path:
            return CapabilityResult.fail("selector or uiref_id and file_path required")
        if not Path(normalized_path).exists():
            return CapabilityResult.fail(
                "upload_file_not_found",
                data={
                    "error_code": "upload_file_not_found",
                    "file_path": normalized_path,
                },
            )
        if not selector or not file_path:
            if not uiref_id or not file_path:
                return CapabilityResult.fail("selector or uiref_id and file_path required")
            resolved = await self._resolve_uiref(uiref_id, params.get("timeout", 5000))
            if not resolved.success:
                return CapabilityResult.fail(
                    f"Failed to resolve UIRef: {uiref_id}",
                    data=resolved.data,
                )
            element = resolved.data.get("element")
            if isinstance(element, dict):
                return CapabilityResult.fail("UIRef resolved to coordinates; cannot upload")
            if not hasattr(element, "set_input_files"):
                return self._upload_not_supported(normalized_path)
            try:
                await element.set_input_files(normalized_path)
                return CapabilityResult.ok({"uploaded": normalized_path})
            except Exception as exc:  # noqa: BLE001
                return self._normalize_upload_error(exc, normalized_path)

        target = str(selector).strip()
        if not target:
            return CapabilityResult.fail("selector or uiref_id and file_path required")
        candidates = [
            self._page.get_by_label(target, exact=True),
            self._page.get_by_label(target),
        ]
        last_error = ""
        for locator in candidates:
            try:
                if await locator.count() <= 0:
                    continue
                first = locator.first
                if not hasattr(first, "set_input_files"):
                    return self._upload_not_supported(normalized_path)
                await first.set_input_files(normalized_path)
                return CapabilityResult.ok({"uploaded": normalized_path})
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                if self._is_upload_not_supported_error(last_error):
                    return self._upload_not_supported(normalized_path)
                continue
        return CapabilityResult.fail(last_error or f"upload target not found: {target}")

    @staticmethod
    def _is_upload_not_supported_error(error_message: str) -> bool:
        text = str(error_message or "").lower()
        markers = (
            "set_input_files",
            "setinputfiles",
            "upload not supported",
            "file chooser",
        )
        return any(marker in text for marker in markers)

    def _normalize_upload_error(self, exc: Exception, file_path: str) -> CapabilityResult:
        message = str(exc or "")
        if self._is_upload_not_supported_error(message):
            return self._upload_not_supported(file_path)
        return CapabilityResult.fail(message or "upload_failed")

    @staticmethod
    def _upload_not_supported(file_path: str) -> CapabilityResult:
        return CapabilityResult.fail(
            "upload_not_supported",
            data={
                "error_code": "upload_not_supported",
                "requires_manual_upload": True,
                "file_path": file_path,
                "user_message": "Manual upload required in current browser automation mode.",
            },
        )

    async def _resolve_uiref(self, uiref_id: str, timeout_ms: int) -> CapabilityResult:
        resolver = get_uiref_resolver()
        result = await resolver.resolve(self._ensure_uiref_id(uiref_id), self._page, timeout_ms)
        if not result.success:
            return CapabilityResult.fail(
                f"UIRef resolution failed: {uiref_id}",
                data={
                    "uiref_id": uiref_id,
                    "attempted_locators": [
                        {"type": loc.type.value, "result": res}
                        for loc, res in result.all_tried
                    ],
                },
            )
        return CapabilityResult.ok({"element": result.element})

    @staticmethod
    def _ensure_uiref_id(uiref_id: str) -> str:
        return uiref_id

    async def _emit_event(
        self,
        event_type: EventType,
        capability: Capability,
        payload: dict[str, Any],
        context: ExecutionContext,
    ) -> None:
        try:
            await EventEmitter.emit(
                event_type,
                {
                    "capability": capability.value,
                    "payload": payload,
                    "step_id": context.step_id,
                },
            )
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))

    @property
    def page(self) -> Page | None:
        """Return the owner task's current Playwright page, never a retained foreign page."""
        return self._page if self._scope_matches() else None
