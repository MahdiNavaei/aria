"""ARIA UI Components - Professional Bilingual Components."""

from typing import Any

from aria.ui.components.activity_log import render_activity_log
from aria.ui.components.agent_controls import render_agent_controls, render_goal_input
from aria.ui.components.browser_view import render_browser_controls, render_browser_view
from aria.ui.components.chat import add_message, render_chat
from aria.ui.components.hitl_panel import render_hitl_panel
from aria.ui.components.status_bar import render_status_bar
from aria.ui.components.step_panel import render_step_panel


def is_voice_available() -> bool:
    """Lazy proxy to avoid importing voice extras at package import time."""
    from aria.ui.components.voice_input import is_voice_available as _is_voice_available

    return _is_voice_available()


def render_voice_input(*args: Any, **kwargs: Any) -> str | None:
    """Lazy proxy to voice input component."""
    from aria.ui.components.voice_input import render_voice_input as _render_voice_input

    return _render_voice_input(*args, **kwargs)


def render_voice_button_simple(*args: Any, **kwargs: Any) -> str | None:
    """Lazy proxy to simple voice button component."""
    from aria.ui.components.voice_input import (
        render_voice_button_simple as _render_voice_button_simple,
    )

    return _render_voice_button_simple(*args, **kwargs)

__all__ = [
    "add_message",
    "is_voice_available",
    "render_activity_log",
    "render_agent_controls",
    "render_browser_controls",
    "render_browser_view",
    "render_chat",
    "render_goal_input",
    "render_hitl_panel",
    "render_status_bar",
    "render_step_panel",
    "render_voice_button_simple",
    "render_voice_input",
]
