"""Desktop automation adapter using pyautogui and pywinauto."""

from __future__ import annotations

import platform
import time
from typing import Any


from aria.config import get_settings
from aria.core.hand.capability import (
    Capability,
    CapabilityAdapter,
    CapabilityCategory,
    CapabilityResult,
    ExecutionContext,
)
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _get_pyautogui() -> Any:
    """Load PyAutoGUI only when a desktop capability is used."""
    try:
        import pyautogui as desktop_backend  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("Desktop automation is unavailable on this host") from exc
    return desktop_backend

if platform.system() == "Windows":
    try:
        from pywinauto import Application, Desktop  # type: ignore
        from pywinauto.findwindows import ElementNotFoundError  # type: ignore
        from pywinauto.controls.uiawrapper import UIAWrapper  # type: ignore

        PYWINAUTO_AVAILABLE = True
    except (ImportError, OSError):
        PYWINAUTO_AVAILABLE = False
        Application = None  # type: ignore[assignment]
        Desktop = None  # type: ignore[assignment]
        ElementNotFoundError = Exception  # type: ignore[assignment]
        UIAWrapper = None  # type: ignore[assignment]
else:
    PYWINAUTO_AVAILABLE = False
    Application = None  # type: ignore[assignment]
    Desktop = None  # type: ignore[assignment]
    ElementNotFoundError = Exception  # type: ignore[assignment]
    UIAWrapper = None  # type: ignore[assignment]


class DesktopAdapter(CapabilityAdapter):
    """Desktop automation adapter."""

    def __init__(self) -> None:
        """Initialize desktop adapter."""
        self._current_app = None
        self._pywinauto_app: Application | None = None
        self._active_window: UIAWrapper | None = None

    @property
    def category(self) -> CapabilityCategory:
        """Return capability category."""
        return CapabilityCategory.DESKTOP

    @property
    def capabilities(self) -> list[Capability]:
        """Return list of supported capabilities."""
        return [
            Capability.DESKTOP_CLICK,
            Capability.DESKTOP_TYPE,
            Capability.DESKTOP_HOTKEY,
            Capability.DESKTOP_SCREENSHOT,
            Capability.DESKTOP_FIND_WINDOW,
            Capability.DESKTOP_FOCUS_WINDOW,
            Capability.DESKTOP_WINDOW_LIST,
            Capability.DESKTOP_WINDOW_MAXIMIZE,
            Capability.DESKTOP_WINDOW_MINIMIZE,
            Capability.DESKTOP_WINDOW_CLOSE,
            Capability.DESKTOP_UI_FIND,
            Capability.DESKTOP_UI_CLICK,
            Capability.DESKTOP_UI_TYPE,
            Capability.DESKTOP_UI_TREE,
            Capability.DESKTOP_MOVE_MOUSE,
        ]

    async def initialize(self) -> None:
        """Initialize desktop adapter."""
        settings = get_settings().hand.desktop
        _get_pyautogui().FAILSAFE = settings.fail_safe
        _get_pyautogui().PAUSE = settings.pause
        logger.info("Desktop adapter initialized", fail_safe=settings.fail_safe)

    async def cleanup(self) -> None:
        """Cleanup desktop adapter (no-op)."""
        return

    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Execute desktop capability."""
        start_time = time.time()
        await self._emit_event(
            EventType.HAND_EXECUTION_STARTED,
            capability,
            {"parameters": parameters},
            context,
        )

        try:
            result = await self._execute_capability(capability, parameters)
            result.duration_ms = int((time.time() - start_time) * 1000)
            await self._emit_event(
                EventType.HAND_EXECUTION_COMPLETED,
                capability,
                {"success": result.success, "duration_ms": result.duration_ms},
                context,
            )
            return result
        except Exception as exc:
            logger.exception("Desktop execution failed", capability=capability.value)
            duration_ms = int((time.time() - start_time) * 1000)
            await self._emit_event(
                EventType.HAND_EXECUTION_FAILED,
                capability,
                {"error": str(exc), "duration_ms": duration_ms},
                context,
            )
            return CapabilityResult.fail(str(exc), duration_ms=duration_ms)

    async def _execute_capability(  # noqa: PLR0911
        self,
        capability: Capability,
        parameters: dict[str, Any],
    ) -> CapabilityResult:
        if capability in {
            Capability.DESKTOP_FIND_WINDOW,
            Capability.DESKTOP_FOCUS_WINDOW,
            Capability.DESKTOP_WINDOW_LIST,
            Capability.DESKTOP_WINDOW_MAXIMIZE,
            Capability.DESKTOP_WINDOW_MINIMIZE,
            Capability.DESKTOP_WINDOW_CLOSE,
            Capability.DESKTOP_UI_FIND,
            Capability.DESKTOP_UI_CLICK,
            Capability.DESKTOP_UI_TYPE,
            Capability.DESKTOP_UI_TREE,
        }:
            if not PYWINAUTO_AVAILABLE:
                return CapabilityResult.fail("PyWinAuto not available (Windows only)")
            return await self._execute_pywinauto_capability(capability, parameters)

        if capability == Capability.DESKTOP_CLICK:
            return await self._click(parameters)
        if capability == Capability.DESKTOP_TYPE:
            return await self._type(parameters)
        if capability == Capability.DESKTOP_HOTKEY:
            return await self._hotkey(parameters)
        if capability == Capability.DESKTOP_SCREENSHOT:
            return await self._screenshot(parameters)
        if capability == Capability.DESKTOP_FIND_WINDOW:
            return await self._find_window(parameters)
        if capability == Capability.DESKTOP_FOCUS_WINDOW:
            return await self._focus_window(parameters)
        if capability == Capability.DESKTOP_MOVE_MOUSE:
            return await self._move_mouse(parameters)
        return CapabilityResult.fail(f"Unknown capability: {capability}")

    async def _click(self, params: dict[str, Any]) -> CapabilityResult:
        x = params.get("x")
        y = params.get("y")
        button = params.get("button", "left")
        clicks = params.get("clicks", 1)
        if x is None or y is None:
            return CapabilityResult.fail("x and y coordinates required")
        _get_pyautogui().click(x, y, clicks=clicks, button=button)
        return CapabilityResult.ok({"clicked_at": (x, y)})

    async def _type(self, params: dict[str, Any]) -> CapabilityResult:
        text = params.get("text", "")
        interval = params.get("interval", 0.05)
        # Check if text is ASCII-only (PyAutoGUI.typewrite only handles ASCII)
        if text.isascii():
            _get_pyautogui().typewrite(text, interval=interval)
        else:
            # For Unicode text (Persian, etc.), use clipboard paste
            try:
                import pyperclip  # noqa: PLC0415
                pyperclip.copy(text)
                _get_pyautogui().hotkey("ctrl", "v")
            except ImportError:
                return CapabilityResult.fail(
                    "Unicode typing requires 'pyperclip' package for reliable clipboard paste",
                )
        return CapabilityResult.ok({"typed": text[:50]})

    async def _hotkey(self, params: dict[str, Any]) -> CapabilityResult:
        keys = params.get("keys", [])
        if not keys:
            return CapabilityResult.fail("keys list required")
        _get_pyautogui().hotkey(*keys)
        return CapabilityResult.ok({"pressed": "+".join(keys)})

    async def _screenshot(self, params: dict[str, Any]) -> CapabilityResult:
        from aria.core.eye import get_eye  # noqa: PLC0415

        region = params.get("region")
        eye = await get_eye()
        screenshot = await eye.screenshot_service.capture_desktop(region=region)
        return CapabilityResult.ok(
            {"screenshot_ref": screenshot.ref},
            screenshot_ref=screenshot.ref,
        )

    async def _find_window(self, params: dict[str, Any]) -> CapabilityResult:
        title = params.get("title")
        if not title:
            return CapabilityResult.fail("title required")
        try:
            windows = _get_pyautogui().getWindowsWithTitle(title)
            if windows:
                win = windows[0]
                return CapabilityResult.ok(
                    {
                        "found": True,
                        "title": win.title,
                        "position": (win.left, win.top),
                        "size": (win.width, win.height),
                    },
                )
            return CapabilityResult.ok({"found": False})
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _focus_window(self, params: dict[str, Any]) -> CapabilityResult:
        title = params.get("title")
        if not title:
            return CapabilityResult.fail("title required")
        try:
            windows = _get_pyautogui().getWindowsWithTitle(title)
            if windows:
                windows[0].activate()
                return CapabilityResult.ok({"focused": title})
            return CapabilityResult.fail(f"Window not found: {title}")
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _move_mouse(self, params: dict[str, Any]) -> CapabilityResult:
        x = params.get("x")
        y = params.get("y")
        duration = params.get("duration", 0.5)
        if x is None or y is None:
            return CapabilityResult.fail("x and y coordinates required")
        _get_pyautogui().moveTo(x, y, duration=duration)
        return CapabilityResult.ok({"moved_to": (x, y)})

    async def _execute_pywinauto_capability(
        self,
        capability: Capability,
        parameters: dict[str, Any],
    ) -> CapabilityResult:
        if capability == Capability.DESKTOP_FIND_WINDOW:
            return await self._window_find(parameters)
        if capability == Capability.DESKTOP_FOCUS_WINDOW:
            return await self._window_focus(parameters)
        if capability == Capability.DESKTOP_WINDOW_LIST:
            return await self._window_list()
        if capability == Capability.DESKTOP_WINDOW_MAXIMIZE:
            return await self._window_maximize()
        if capability == Capability.DESKTOP_WINDOW_MINIMIZE:
            return await self._window_minimize()
        if capability == Capability.DESKTOP_WINDOW_CLOSE:
            return await self._window_close()
        if capability == Capability.DESKTOP_UI_FIND:
            return await self._ui_find(parameters)
        if capability == Capability.DESKTOP_UI_CLICK:
            return await self._ui_click(parameters)
        if capability == Capability.DESKTOP_UI_TYPE:
            return await self._ui_type(parameters)
        if capability == Capability.DESKTOP_UI_TREE:
            return await self._ui_tree()
        return CapabilityResult.fail(f"Unknown pywinauto capability: {capability}")

    async def _window_find(self, params: dict[str, Any]) -> CapabilityResult:
        title = params.get("title")
        class_name = params.get("class_name")
        timeout = float(params.get("timeout", 10))
        cpu_threshold = float(params.get("cpu_threshold", 5.0))
        cpu_wait_timeout = float(params.get("cpu_wait_timeout", 8.0))
        if not title and not class_name:
            return CapabilityResult.fail("title or class_name required")
        try:
            if title:
                app = Application(backend="uia").connect(title_re=f".*{title}.*")
            else:
                app = Application(backend="uia").connect(class_name=class_name)
            self._pywinauto_app = app
            self._wait_for_app_idle(app, cpu_threshold=cpu_threshold, timeout=cpu_wait_timeout)
            self._active_window = app.top_window()
            try:
                self._active_window.wait("exists enabled visible ready", timeout=timeout)
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Window readiness wait failed",
                    title=title,
                    class_name=class_name,
                    error=str(exc),
                )
            return CapabilityResult.ok(
                {
                    "window_title": self._active_window.window_text(),
                    "window_handle": self._active_window.handle,
                },
            )
        except ElementNotFoundError:
            return CapabilityResult.fail(f"Window not found: {title or class_name}")
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _window_focus(self, params: dict[str, Any]) -> CapabilityResult:
        timeout = float(params.get("timeout", 5))
        if not self._active_window:
            title = params.get("title")
            if title:
                find_result = await self._window_find({"title": title})
                if not find_result.success:
                    return find_result
            else:
                return CapabilityResult.fail("No active window. Call find first.")

        try:
            try:
                self._active_window.wait("exists enabled visible ready", timeout=timeout)
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Focus readiness wait failed",
                    title=params.get("title"),
                    error=str(exc),
                )
            self._active_window.set_focus()
            return CapabilityResult.ok({"focused": self._active_window.window_text()})
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _window_maximize(self) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window")
        try:
            self._active_window.maximize()
            return CapabilityResult.ok()
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _window_minimize(self) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window")
        try:
            self._active_window.minimize()
            return CapabilityResult.ok()
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _window_close(self) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window")
        try:
            self._active_window.close()
            self._active_window = None
            return CapabilityResult.ok()
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _window_list(self) -> CapabilityResult:
        if Desktop is None:
            return CapabilityResult.fail("PyWinAuto desktop not available")
        try:
            windows = Desktop(backend="uia").windows()
            visible = [
                {
                    "title": win.window_text(),
                    "handle": win.handle,
                    "visible": win.is_visible(),
                }
                for win in windows
                if win.is_visible()
            ]
            return CapabilityResult.ok({"windows": visible})
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _ui_find(self, params: dict[str, Any]) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window. Call window.find first.")

        auto_id = params.get("automation_id")
        control_type = params.get("control_type")
        name = params.get("name")
        timeout = float(params.get("timeout", 5))

        try:
            criteria: dict[str, Any] = {}
            if auto_id:
                criteria["auto_id"] = auto_id
            if control_type:
                criteria["control_type"] = control_type
            if name:
                criteria["title"] = name

            element = self._active_window.child_window(**criteria)
            element.wait("exists enabled visible ready", timeout=timeout)
            rect = element.rectangle()
            return CapabilityResult.ok(
                {
                    "element_name": element.window_text(),
                    "control_type": element.element_info.control_type,
                    "rectangle": rect._asdict(),  # noqa: SLF001
                },
            )
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(f"Element not found: {exc}")

    async def _ui_click(self, params: dict[str, Any]) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window. Call window.find first.")

        auto_id = params.get("automation_id")
        name = params.get("name")
        timeout = float(params.get("timeout", 5))
        try:
            criteria: dict[str, Any] = {}
            if auto_id:
                criteria["auto_id"] = auto_id
            if name:
                criteria["title"] = name
            element = self._active_window.child_window(**criteria)
            element.wait("exists enabled visible ready", timeout=timeout)
            element.click_input()
            return CapabilityResult.ok()
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _ui_type(self, params: dict[str, Any]) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window. Call window.find first.")

        auto_id = params.get("automation_id")
        name = params.get("name")
        text = params.get("text", "")
        timeout = float(params.get("timeout", 5))
        try:
            criteria: dict[str, Any] = {}
            if auto_id:
                criteria["auto_id"] = auto_id
            if name:
                criteria["title"] = name
            element = self._active_window.child_window(**criteria)
            element.wait("exists enabled visible ready", timeout=timeout)
            element.type_keys(text, with_spaces=True)
            return CapabilityResult.ok()
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

    async def _ui_tree(self) -> CapabilityResult:
        if not self._active_window:
            return CapabilityResult.fail("No active window. Call window.find first.")

        def element_to_dict(
            element: UIAWrapper, depth: int = 0, max_depth: int = 3,
        ) -> dict[str, Any] | None:
            if depth > max_depth:
                return None
            children = []
            if depth < max_depth:
                for child in element.children():
                    child_dict = element_to_dict(child, depth + 1, max_depth)
                    if child_dict:
                        children.append(child_dict)
            return {
                "name": element.window_text(),
                "control_type": element.element_info.control_type,
                "automation_id": element.element_info.automation_id,
                "children": children,
            }

        try:
            tree = element_to_dict(self._active_window)
            return CapabilityResult.ok({"ui_tree": tree})
        except Exception as exc:  # noqa: BLE001
            return CapabilityResult.fail(str(exc))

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

    @staticmethod
    def _wait_for_app_idle(
        app: Application | None,
        *,
        cpu_threshold: float,
        timeout: float,
    ) -> None:
        if app is None:
            return
        try:
            app.wait_cpu_usage_lower(threshold=cpu_threshold, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Application idle wait failed", error=str(exc))
