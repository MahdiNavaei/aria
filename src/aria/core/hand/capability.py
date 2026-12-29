"""Capability interfaces for Hand adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.core.schemas.execution import ExecutionContext


class CapabilityCategory(str, Enum):
    """Capability categories for adapters."""

    WEB = "web"
    DESKTOP = "desktop"
    CURSOR = "cursor"
    ML = "ml"
    FILE = "file"
    FS = "fs"
    GIT = "git"
    REPO = "repo"


class Capability(str, Enum):
    """All available capabilities."""

    WEB_NAVIGATE = "web.navigate"
    WEB_AGENT = "web.agent"
    WEB_CLICK = "web.click"
    WEB_FILL = "web.fill"
    WEB_SELECT = "web.select"
    WEB_EXTRACT = "web.extract"
    WEB_SCREENSHOT = "web.screenshot"
    WEB_SCROLL = "web.scroll"
    WEB_WAIT = "web.wait"
    WEB_UPLOAD = "web.upload"

    DESKTOP_CLICK = "desktop.click"
    DESKTOP_TYPE = "desktop.type"
    DESKTOP_HOTKEY = "desktop.hotkey"
    DESKTOP_SCREENSHOT = "desktop.screenshot"
    DESKTOP_FIND_WINDOW = "desktop.find_window"
    DESKTOP_FOCUS_WINDOW = "desktop.focus_window"
    DESKTOP_WINDOW_LIST = "desktop.window.list"
    DESKTOP_WINDOW_MAXIMIZE = "desktop.window.maximize"
    DESKTOP_WINDOW_MINIMIZE = "desktop.window.minimize"
    DESKTOP_WINDOW_CLOSE = "desktop.window.close"
    DESKTOP_UI_FIND = "desktop.ui.find_element"
    DESKTOP_UI_CLICK = "desktop.ui.click_element"
    DESKTOP_UI_TYPE = "desktop.ui.type_in_element"
    DESKTOP_UI_TREE = "desktop.ui.get_tree"
    DESKTOP_MOVE_MOUSE = "desktop.move_mouse"

    CURSOR_OPEN_FILE = "cursor.open_file"
    CURSOR_EDIT = "cursor.edit"
    CURSOR_RUN_COMMAND = "cursor.run_command"
    CURSOR_CHAT = "cursor.chat"

    # Local, workspace-scoped file capability.  An adapter is supplied by the
    # embedding runtime; Hand never provides unrestricted filesystem access.
    FS_WRITE = "fs.write"

    GIT_STATUS = "git.status"
    GIT_DIFF = "git.diff"
    GIT_LOG = "git.log"
    GIT_CREATE_LOCAL_BRANCH = "git.create_local_branch"
    GIT_LOCAL_COMMIT = "git.local_commit"
    REPO_READ_FILE = "repo.read_file"
    REPO_SEARCH = "repo.search"
    REPO_WRITE_FILE = "repo.write_file"
    REPO_EDIT_FILE = "repo.edit_file"
    REPO_MODIFY_DEPENDENCY_MANIFEST = "repo.modify_dependency_manifest"
    REPO_MODIFY_PROTECTED_CONFIG = "repo.modify_protected_config"
    REPO_RENAME_PROTECTED_FILE = "repo.rename_protected_file"

    ML_MATCH_JOB = "ml.match_job"
    ML_GENERATE_COVER_LETTER = "ml.generate_cover_letter"
    ML_EXTRACT_JOB_INFO = "ml.extract_job_info"

    @property
    def category(self) -> CapabilityCategory:
        """Return the category of this capability."""
        prefix = self.value.split(".")[0]
        return CapabilityCategory(prefix)


class CapabilityResult(BaseModel):
    """Result of capability execution."""

    success: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: int = 0
    screenshot_ref: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def ok(
        cls,
        data: dict[str, Any] | None = None,
        **kwargs: Any,  # noqa: ANN401
    ) -> CapabilityResult:
        """Create a successful capability result."""
        return cls(success=True, data=data or {}, **kwargs)

    @classmethod
    def fail(cls, error: str, **kwargs: Any) -> CapabilityResult:  # noqa: ANN401
        """Create a failed capability result."""
        return cls(success=False, error=error, **kwargs)


class CapabilityAdapter(ABC):
    """Base class for capability adapters."""

    @property
    @abstractmethod
    def category(self) -> CapabilityCategory:
        """Return the category this adapter handles."""

    @property
    @abstractmethod
    def capabilities(self) -> list[Capability]:
        """Return list of capabilities this adapter provides."""

    @abstractmethod
    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext,
    ) -> CapabilityResult:
        """Execute a capability with given parameters."""

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize adapter resources."""

    @abstractmethod
    async def cleanup(self) -> None:
        """Cleanup adapter resources."""
