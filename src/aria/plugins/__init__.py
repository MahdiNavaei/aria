"""Domain plugin registry."""

from aria.plugins.cursor import CursorPlugin
from aria.plugins.desktop import DesktopPlugin
from aria.plugins.job_apply import JobApplyPlugin

__all__ = ["CursorPlugin", "DesktopPlugin", "JobApplyPlugin"]
