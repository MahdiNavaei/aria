from __future__ import annotations

import openpyxl
import pytest

from aria.plugins.desktop import DesktopPlugin


@pytest.mark.asyncio
async def test_initialize_without_pywinauto_returns_false(monkeypatch) -> None:
    def _fake_import_module(name: str):
        if name == "pywinauto":
            message = "not installed"
            raise ImportError(message)
        return __import__(name)

    monkeypatch.setattr("aria.plugins.desktop.plugin.importlib.import_module", _fake_import_module)

    plugin = DesktopPlugin()
    ok = await plugin.initialize()
    assert ok is False


@pytest.mark.asyncio
async def test_excel_write_then_read_cell(tmp_path) -> None:
    workbook_path = tmp_path / "sample.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws["A1"] = "initial"
    wb.save(workbook_path)
    wb.close()

    plugin = DesktopPlugin()

    write_result = await plugin.execute(
        "desktop.excel.write_cell",
        {
            "path": str(workbook_path),
            "sheet": "Sheet1",
            "cell": "A1",
            "value": "updated",
        },
        {},
    )
    assert write_result["value"] == "updated"

    read_result = await plugin.execute(
        "desktop.excel.read_cell",
        {
            "path": str(workbook_path),
            "sheet": "Sheet1",
            "cell": "A1",
        },
        {},
    )
    assert read_result["value"] == "updated"


@pytest.mark.asyncio
async def test_execute_unknown_capability_raises() -> None:
    plugin = DesktopPlugin()
    with pytest.raises(ValueError, match="Unknown capability"):
        await plugin.execute("desktop.unknown", {}, {})


@pytest.mark.asyncio
async def test_window_focus_requires_pywinauto_backend() -> None:
    plugin = DesktopPlugin()
    with pytest.raises(RuntimeError, match="pywinauto"):
        await plugin.execute("desktop.window.focus", {"pid": 1234}, {})
