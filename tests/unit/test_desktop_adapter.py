"""Tests for DesktopAdapter."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

from aria.core.hand.capability import Capability, CapabilityResult, ExecutionContext


def _ctx() -> ExecutionContext:
    """Create a test ExecutionContext."""
    return ExecutionContext(session_id="test", domain="test")


@pytest.fixture
def mock_pyautogui():
    """Mock pyautogui to prevent real mouse/keyboard actions."""
    mock = MagicMock()
    mock.FAILSAFE = True
    mock.PAUSE = 0.1
    mock.size.return_value = (1920, 1080)
    mock.position.return_value = (500, 500)
    with (
        patch("aria.adapters.desktop.adapter._get_pyautogui", return_value=mock),
        patch("aria.core.eye.screenshot._get_pyautogui", return_value=mock),
    ):
        yield mock


@pytest.mark.asyncio
async def test_desktop_click(mock_pyautogui):
    """Desktop click should call pyautogui.click."""
    from aria.adapters.desktop.adapter import DesktopAdapter

    adapter = DesktopAdapter()
    result = await adapter.execute(Capability.DESKTOP_CLICK, {"x": 100, "y": 200}, _ctx())

    assert result.success
    mock_pyautogui.click.assert_called_once()
    args = mock_pyautogui.click.call_args
    assert args[0][0] == 100 and args[0][1] == 200


@pytest.mark.asyncio
async def test_desktop_type_ascii(mock_pyautogui):
    """Desktop type with ASCII text should use typewrite."""
    from aria.adapters.desktop.adapter import DesktopAdapter

    adapter = DesktopAdapter()
    result = await adapter.execute(
        Capability.DESKTOP_TYPE, {"text": "hello", "interval": 0.05}, _ctx(),
    )

    assert result.success
    mock_pyautogui.typewrite.assert_called_once_with("hello", interval=0.05)


@pytest.mark.asyncio
async def test_desktop_hotkey(mock_pyautogui):
    """Desktop hotkey should call pyautogui.hotkey."""
    from aria.adapters.desktop.adapter import DesktopAdapter

    adapter = DesktopAdapter()
    result = await adapter.execute(Capability.DESKTOP_HOTKEY, {"keys": ["ctrl", "c"]}, _ctx())

    assert result.success
    mock_pyautogui.hotkey.assert_called_once_with("ctrl", "c")


@pytest.mark.asyncio
async def test_desktop_screenshot(mock_pyautogui):
    """Desktop screenshot should call pyautogui.screenshot."""
    from aria.adapters.desktop.adapter import DesktopAdapter

    mock_pyautogui.screenshot.return_value = Image.new("RGB", (4, 4), "white")

    adapter = DesktopAdapter()
    result = await adapter.execute(Capability.DESKTOP_SCREENSHOT, {}, _ctx())

    assert result.success
    mock_pyautogui.screenshot.assert_called_once()
    assert result.data is not None


def test_desktop_adapter_capabilities():
    """DesktopAdapter should list all supported capabilities."""
    from aria.adapters.desktop.adapter import DesktopAdapter

    adapter = DesktopAdapter()
    caps = adapter.capabilities
    assert Capability.DESKTOP_CLICK in caps
    assert Capability.DESKTOP_TYPE in caps
    assert Capability.DESKTOP_HOTKEY in caps
    assert Capability.DESKTOP_SCREENSHOT in caps
