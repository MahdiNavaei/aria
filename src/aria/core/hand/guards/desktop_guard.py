"""Desktop safety guardrails for dangerous actions and stabilization hints."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True, frozen=True)
class DesktopGuardDecision:
    """Decision for one desktop action before execution."""

    allowed: bool
    require_human: bool = False
    reason: str = ""
    error_code: str | None = None


class DesktopGuard:
    """Deterministic checks for potentially destructive desktop operations."""

    _HUMAN_REQUIRED_CAPABILITIES = {
        "desktop.window.close",
        "desktop.hotkey",
        "desktop.click",
        "desktop.type",
        "desktop.ui.click_element",
        "desktop.ui.type_in_element",
    }

    _BLOCKED_HOTKEYS = {
        "alt+f4",
        "ctrl+alt+del",
        "win+l",
        "win+r",
        "ctrl+shift+esc",
        "alt+tab",
        "ctrl+alt+t",
        "ctrl+shift+p",
    }

    def evaluate(self, capability: str, parameters: dict[str, Any]) -> DesktopGuardDecision:
        """Evaluate desktop action safety requirements."""
        if not str(capability).startswith("desktop."):
            return DesktopGuardDecision(allowed=True)
        if self._is_uac_detected(parameters):
            return DesktopGuardDecision(
                allowed=False,
                require_human=True,
                reason="UAC or privileged dialog detected; execution paused for human review",
                error_code="HAND_UAC_DETECTED",
            )

        if self._requires_scope(capability):
            has_scope = parameters.get("window_handle") is not None or parameters.get("window_pid") is not None
            if not has_scope:
                return DesktopGuardDecision(
                    allowed=False,
                    require_human=True,
                    reason="Desktop side-effect action requires process_id/window_handle scoped target",
                    error_code="desktop_scope_required",
                )

        if capability in self._HUMAN_REQUIRED_CAPABILITIES:
            return DesktopGuardDecision(
                allowed=False,
                require_human=True,
                reason=f"Capability requires explicit human confirmation: {capability}",
                error_code="HAND_SIDE_EFFECT_REQUIRES_HITL",
            )
        if capability == "desktop.hotkey":
            raw_keys = parameters.get("keys")
            keys = [str(item).strip().lower() for item in (raw_keys or []) if str(item).strip()]
            combo = "+".join(keys)
            if combo in self._BLOCKED_HOTKEYS:
                return DesktopGuardDecision(
                    allowed=False,
                    require_human=True,
                    reason=f"Blocked dangerous desktop hotkey: {combo}",
                    error_code="desktop_hotkey_blocked",
                )
        return DesktopGuardDecision(allowed=True)

    @staticmethod
    def _requires_scope(capability: str) -> bool:
        return capability in {
            "desktop.click",
            "desktop.type",
            "desktop.hotkey",
            "desktop.ui.click_element",
            "desktop.ui.type_in_element",
            "desktop.window.close",
        }

    @staticmethod
    def _is_uac_detected(parameters: dict[str, Any]) -> bool:
        dialog_title = str(parameters.get("dialog_title") or "").strip().lower()
        if not dialog_title:
            return bool(parameters.get("uac_prompt_detected", False))
        return "uac" in dialog_title or "permission" in dialog_title
