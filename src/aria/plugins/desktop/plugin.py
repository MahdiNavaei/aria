"""Desktop plugin for Windows automation and spreadsheet operations."""

from __future__ import annotations

import asyncio
import importlib
import os
import signal
from pathlib import Path
from typing import Any, ClassVar

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DesktopPlugin:
    """Plugin for desktop automation capabilities."""

    name = "desktop"
    version = "1.0.0"

    capabilities: ClassVar[list[str]] = [
        "desktop.app.launch",
        "desktop.app.close",
        "desktop.excel.open_workbook",
        "desktop.excel.write_cell",
        "desktop.excel.read_cell",
        "desktop.window.focus",
        "desktop.window.minimize",
    ]

    def __init__(self) -> None:
        """Initialize optional automation backend and process registry."""
        self._application_cls: Any | None = None
        self._launched_processes: dict[int, asyncio.subprocess.Process] = {}

    async def initialize(self) -> bool:
        """Initialize optional pywinauto backend."""
        try:
            module = importlib.import_module("pywinauto")
            self._application_cls = getattr(module, "Application", None)
        except ImportError:
            self._application_cls = None
        ready = self._application_cls is not None
        if not ready:
            logger.warning("pywinauto is not installed; desktop window controls are disabled")
        return ready

    async def execute(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        """Execute one desktop capability."""
        if capability not in self.capabilities:
            msg = f"Unknown capability: {capability}"
            raise ValueError(msg)

        handler_name = f"_handle_{capability.replace('.', '_')}"
        handler = getattr(self, handler_name, None)
        if handler is None:
            msg = f"No handler for capability: {capability}"
            raise ValueError(msg)
        return await handler(parameters, context or {})

    async def _handle_desktop_app_launch(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        path = str(params.get("path", "")).strip()
        if not path:
            msg = "Missing required parameter: path"
            raise ValueError(msg)

        args = params.get("args", [])
        if isinstance(args, str):
            args = [args]
        if not isinstance(args, list):
            msg = "Parameter 'args' must be a list or string"
            raise TypeError(msg)

        shell = bool(params.get("shell", False))
        command = [path, *[str(arg) for arg in args]]
        if shell:
            command_line = " ".join(command)
            process = await asyncio.create_subprocess_shell(
                command_line,
                cwd=params.get("cwd"),
            )
        else:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=params.get("cwd"),
            )
        self._launched_processes[process.pid] = process
        return {"pid": process.pid}

    async def _handle_desktop_app_close(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        pid = params.get("pid")
        if not isinstance(pid, int):
            msg = "Missing required integer parameter: pid"
            raise TypeError(msg)

        process = self._launched_processes.pop(pid, None)
        if process is not None and process.returncode is None:
            process.terminate()
            return {"closed": True, "pid": pid}

        if os.name == "nt":
            system_root = os.environ.get("SYSTEMROOT", r"C:\Windows")
            taskkill = Path(system_root) / "System32" / "taskkill.exe"
            killer = await asyncio.create_subprocess_exec(
                str(taskkill),
                "/PID",
                str(pid),
                "/F",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await killer.communicate()
            return {"closed": True, "pid": pid}

        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            return {"closed": False, "pid": pid}
        return {"closed": True, "pid": pid}

    async def _handle_desktop_excel_open_workbook(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        workbook, _ = _load_workbook_from_params(params)
        try:
            return {"sheets": list(workbook.sheetnames)}
        finally:
            workbook.close()

    async def _handle_desktop_excel_write_cell(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        workbook, path = _load_workbook_from_params(params)
        try:
            sheet = _select_sheet(workbook, params.get("sheet"))
            cell = str(params.get("cell", "")).strip()
            if not cell:
                msg = "Missing required parameter: cell"
                raise ValueError(msg)
            sheet[cell] = params.get("value")
            save_path = Path(str(params.get("save_path", path)))
            workbook.save(save_path)
            return {
                "path": str(save_path),
                "sheet": sheet.title,
                "cell": cell,
                "value": sheet[cell].value,
            }
        finally:
            workbook.close()

    async def _handle_desktop_excel_read_cell(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        workbook, _ = _load_workbook_from_params(params)
        try:
            sheet = _select_sheet(workbook, params.get("sheet"))
            cell = str(params.get("cell", "")).strip()
            if not cell:
                msg = "Missing required parameter: cell"
                raise ValueError(msg)
            return {
                "sheet": sheet.title,
                "cell": cell,
                "value": sheet[cell].value,
            }
        finally:
            workbook.close()

    async def _handle_desktop_window_focus(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        app = self._connect_window_app(params)
        window = app.top_window()
        window.set_focus()
        return {"focused": True, "window_title": window.window_text()}

    async def _handle_desktop_window_minimize(
        self,
        params: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        _ = context
        app = self._connect_window_app(params)
        window = app.top_window()
        window.minimize()
        return {"minimized": True, "window_title": window.window_text()}

    def _connect_window_app(self, params: dict[str, Any]) -> Any:  # noqa: ANN401
        if self._application_cls is None:
            msg = "pywinauto is required for window management capabilities"
            raise RuntimeError(msg)

        backend = str(params.get("backend", "uia"))
        app = self._application_cls(backend=backend)
        pid = params.get("pid")
        title_re = params.get("title_re")

        if isinstance(pid, int):
            return app.connect(process=pid)
        if isinstance(title_re, str) and title_re:
            return app.connect(title_re=title_re)
        msg = "Provide either 'pid' or 'title_re' for window operations"
        raise ValueError(msg)

    def get_brain_tools(self) -> list[dict[str, Any]]:
        """Return brain-facing desktop tools."""
        return [
            {
                "name": "desktop.app.launch",
                "description": "Launch a desktop application",
                "parameters": {"path": {"type": "string"}, "args": {"type": "array"}},
            },
            {
                "name": "desktop.excel.read_cell",
                "description": "Read one cell from Excel workbook",
                "parameters": {"path": {"type": "string"}, "cell": {"type": "string"}},
            },
            {
                "name": "desktop.excel.write_cell",
                "description": "Write one cell in Excel workbook",
                "parameters": {
                    "path": {"type": "string"},
                    "cell": {"type": "string"},
                    "value": {"type": "string"},
                },
            },
        ]


def _load_workbook_from_params(params: dict[str, Any]) -> tuple[Any, Path]:
    try:
        import openpyxl  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        msg = "openpyxl is required for desktop.excel capabilities"
        raise RuntimeError(msg) from exc

    path_raw = str(params.get("path", "")).strip()
    if not path_raw:
        msg = "Missing required parameter: path"
        raise ValueError(msg)
    path = Path(path_raw)
    if not path.exists():
        msg = f"Workbook not found: {path}"
        raise FileNotFoundError(msg)
    workbook = openpyxl.load_workbook(path)
    return workbook, path


def _select_sheet(workbook: Any, sheet_name: Any) -> Any:  # noqa: ANN401
    if isinstance(sheet_name, str) and sheet_name:
        return workbook[sheet_name]
    return workbook.active


def register_plugin() -> DesktopPlugin:
    """Register desktop plugin."""
    return DesktopPlugin()
