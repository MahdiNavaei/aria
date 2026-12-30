from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from io import BytesIO
from types import SimpleNamespace

from PIL import Image
import pytest

from aria.api import task_runtime
from aria.api.websocket import screenshot_stream
from aria.core.task_scope import active_task_scope, current_task_scope, task_runtime_scope


@pytest.mark.asyncio
async def test_task_scope_revokes_resources_on_cancel_and_prevents_reuse() -> None:
    started = asyncio.Event()
    cleaned = asyncio.Event()

    class Hand:
        async def cleanup(self):
            cleaned.set()

    async def run():
        async with task_runtime_scope("task-a", "user-a") as scope:
            scope.service("hand", Hand)
            started.set()
            await asyncio.Event().wait()

    task = asyncio.create_task(run())
    await started.wait()
    scope = active_task_scope("task-a")
    assert scope is not None
    async with task_runtime_scope("task-b", "user-b"):
        assert current_task_scope() is not scope
    with pytest.raises(RuntimeError, match="task_runtime_scope_unavailable"):
        async with task_runtime_scope("task-a", "user-b"):
            pass
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert cleaned.is_set()
    assert active_task_scope("task-a") is None
    with pytest.raises(RuntimeError, match="task_runtime_scope_closed"):
        scope.service("hand", Hand)


@pytest.mark.asyncio
async def test_scoped_streams_never_fallback_or_deliver_frame_after_scope_ends(monkeypatch) -> None:
    captures: list[str] = []
    sent: list[str] = []
    capturing = asyncio.Event()
    release = asyncio.Event()

    class ScreenshotService:
        has_browser_page = True

        async def capture(self, *, source):
            assert source == "browser"
            captures.append("task-a")
            capturing.set()
            await release.wait()
            buf = BytesIO()
            Image.new("RGB", (8, 8), color="red").save(buf, format="PNG")
            return SimpleNamespace(
                image_bytes=buf.getvalue(), width=8, height=8, timestamp=datetime.now(UTC)
            )

    class Manager:
        async def send_to_session(self, session_id, payload):
            sent.append(session_id)

    monkeypatch.setattr(screenshot_stream, "_get_manager", lambda: Manager())
    streamer = screenshot_stream.ScreenshotStreamer()
    try:
        await streamer.start("no-active-scope")
        async with task_runtime_scope("task-a", "user-a") as scope:
            scope.service("screenshot_service", ScreenshotService)
            await streamer.start("task-a")
            await asyncio.wait_for(capturing.wait(), 2)
        release.set()
        await asyncio.sleep(0.2)
        assert captures == ["task-a"]
        assert sent == []
    finally:
        await streamer.stop()


@pytest.mark.asyncio
async def test_api_executes_brain_in_authenticated_task_scope(monkeypatch) -> None:
    async def never_stopped(**kwargs):
        return False

    monkeypatch.setattr(task_runtime, "_stop_requested", never_stopped)

    class Brain:
        async def run(self, **kwargs):
            scope = current_task_scope()
            assert scope is active_task_scope("task-api")
            assert scope.user_id == "principal-a"
            return {"task_status": "completed"}

    preparation = task_runtime.TaskRunPreparation(True, Brain(), None, None, None, None)
    outcome = await task_runtime.execute_prepared_task(
        preparation=preparation,
        goal="fixture",
        domain="web",
        session_id="task-api",
        user_id="principal-a",
    )
    assert outcome.status == "completed"
    assert active_task_scope("task-api") is None


@pytest.mark.asyncio
async def test_scoped_hand_never_initializes_shared_host_adapters(monkeypatch, tmp_path) -> None:
    from aria.config import get_settings
    from aria.core.eye import screenshot
    from aria.core.hand import hand as hand_module
    from aria.core.hand.capability import Capability

    settings = get_settings()
    monkeypatch.setattr(settings.hand, "adapters", ["desktop", "cursor", "ml"])
    monkeypatch.setattr(settings.eye.screenshot, "dir", str(tmp_path))
    initialized = []

    class Adapter:
        def __init__(self):
            initialized.append("constructed")

        async def initialize(self):
            initialized.append("initialized")

        async def cleanup(self):
            initialized.append("cleaned")

    monkeypatch.setattr(hand_module, "DesktopAdapter", Adapter)
    monkeypatch.setattr(hand_module, "CursorAdapter", Adapter)
    monkeypatch.setattr(screenshot, "_get_pyautogui", lambda: pytest.fail("Desktop backend accessed"))
    async with task_runtime_scope("task-headless", "principal-a"):
        hand = await hand_module.get_hand()
        assert hand.get_adapter(Capability.DESKTOP_CLICK) is None
        assert hand.get_adapter(Capability.CURSOR_OPEN_FILE) is None
        assert hand.get_adapter(Capability.ML_EXTRACT_JOB_INFO) is not None
        for capability in (Capability.DESKTOP_CLICK, Capability.CURSOR_RUN_COMMAND):
            result = await hand.execute(capability, {})
            assert not result.success
            assert result.data["error_code"] == "isolated_runtime_required"
        with pytest.raises(RuntimeError, match="Shared desktop capture"):
            await screenshot.get_screenshot_service().capture(source="desktop")
        assert initialized == []

    # No scoped API task: the local CLI keeps configured adapters.
    local = hand_module.Hand()
    await local.initialize()
    assert local.get_adapter(Capability.DESKTOP_CLICK) is not None
    assert local.get_adapter(Capability.CURSOR_OPEN_FILE) is not None
    await local.cleanup()
    assert initialized.count("initialized") == 2
    assert initialized.count("cleaned") == 2
