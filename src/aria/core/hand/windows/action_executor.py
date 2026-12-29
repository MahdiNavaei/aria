"""Reliable Windows action execution helpers."""

from __future__ import annotations

import asyncio
from typing import Any

from aria.observability.windows.signals import emit_signal


class WindowsActionExecutor:
    """Execute common Windows UI actions in a single deterministic attempt."""

    def __init__(self, max_attempts: int = 1) -> None:
        self._max_attempts = 1 if max_attempts <= 1 else 1

    async def click(self, element: Any, *, verifier: Any | None = None) -> bool:  # noqa: ANN401
        """Perform one click and optional deterministic effect verification."""
        try:
            await asyncio.sleep(0.05)
            element.click_input()
            if verifier is not None:
                return bool(verifier())
            return True
        except Exception as exc:  # noqa: BLE001
            emit_signal(
                "automation.click_intercepted",
                "Windows click failed",
                details={"attempt": 1, "error": str(exc)},
            )
            return False

    async def type_text(
        self,
        element: Any,
        text: str,
        *,
        clear_before_type: bool = True,
        verifier: Any | None = None,  # noqa: ANN401
    ) -> bool:
        """Type text into an element with value-pattern validation."""
        try:
            if clear_before_type:
                element.set_edit_text("")
            element.type_keys(text, with_spaces=True, pause=0.05)
            actual = self._read_element_text(element)
            if verifier is not None:
                return bool(verifier(actual))
            return bool(text in actual or actual == text)
        except Exception as exc:  # noqa: BLE001
            emit_signal(
                "automation.type_failed",
                "Windows typing failed",
                details={"attempt": 1, "error": str(exc)},
            )
            return False

    async def scroll(self, element: Any, amount: int = 100) -> bool:
        """Scroll element viewport."""
        try:
            element.scroll("down", amount)
            await asyncio.sleep(0.05)
            return True
        except Exception as exc:  # noqa: BLE001
            emit_signal(
                "automation.timeout",
                "Windows scroll failed",
                details={"error": str(exc), "amount": amount},
            )
            return False

    @staticmethod
    def _read_element_text(element: Any) -> str:
        """Read element value with UIA-aware fallback chain."""
        try:
            iface = getattr(element, "iface_value", None)
            if iface is not None and hasattr(iface, "CurrentValue"):
                value = str(iface.CurrentValue or "")
                if value:
                    return value
        except Exception:  # noqa: BLE001
            pass
        try:
            return str(element.window_text() or "")
        except Exception:  # noqa: BLE001
            return ""
