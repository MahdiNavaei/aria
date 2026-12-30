from __future__ import annotations

import asyncio
import base64
from io import BytesIO

from PIL import Image
import pytest

from aria.api.websocket import screenshot_stream
from aria.config import get_settings
from aria.core.eye import get_eye
from aria.core.eye.screenshot import get_screenshot_service
from aria.core.hand.capability import Capability
from aria.core.hand.hand import get_hand
from aria.core.hand.uiref_resolver import get_uiref_resolver
from aria.core.task_scope import task_runtime_scope, active_task_scope


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_two_task_browser_contexts_and_streams_are_isolated(
    skip_if_not_e2e, monkeypatch, tmp_path
):
    settings = get_settings()
    # Exercise the default adapter list, not a browser-only test fixture.
    monkeypatch.setattr(settings.hand, "adapters", ["browser", "desktop", "cursor", "ml"])
    monkeypatch.setattr(settings.hand.browser, "headless", True)
    monkeypatch.setattr(settings.hand.browser, "slow_mo", 0)
    monkeypatch.setattr(settings.eye.screenshot, "dir", str(tmp_path))
    monkeypatch.setattr(settings.ui.screenshot_streaming, "interval_ms", 200)
    ready = {"a": asyncio.Event(), "b": asyncio.Event()}
    finish = asyncio.Event()
    received = {"a": asyncio.Event(), "b": asyncio.Event()}
    pages = {}
    services = {}
    memories = {}
    pixels = {}

    class Manager:
        async def send_to_session(self, session_id, payload):
            with Image.open(BytesIO(base64.b64decode(payload["data"]))) as image:
                pixels[session_id] = image.convert("RGB").getpixel((2, 2))
            received[session_id].set()

    monkeypatch.setattr(screenshot_stream, "_get_manager", lambda: Manager())
    streamer = screenshot_stream.ScreenshotStreamer()

    async def worker(task_id, color):
        async with task_runtime_scope(task_id, f"owner-{task_id}"):
            eye = await get_eye()
            hand = await get_hand()
            assert hand.get_adapter(Capability.DESKTOP_SCREENSHOT) is None
            assert hand.get_adapter(Capability.CURSOR_OPEN_FILE) is None
            assert hand.get_adapter(Capability.ML_EXTRACT_JOB_INFO) is not None
            with pytest.raises(RuntimeError, match="Shared desktop capture"):
                await eye.screenshot_service.capture_desktop()
            adapter = hand.get_adapter(Capability.WEB_NAVIGATE)
            page = adapter.page
            pages[task_id] = page
            services[task_id] = eye.screenshot_service
            memories[task_id] = eye.uiref_extractor.semantic_memory
            assert get_uiref_resolver().semantic_memory is memories[task_id]
            assert eye.screenshot_service is get_screenshot_service()

            async def fixture(route):
                await route.fulfill(
                    status=200,
                    content_type="text/html",
                    body=f'<html><body style="background:{color}">Fixture {task_id}</body></html>',
                )

            await page.route("**/*", fixture)
            await page.goto("https://example.com/")
            await page.evaluate("value => localStorage.setItem('test-owner',value)", task_id)
            await page.context.add_cookies(
                [{"name": "owner", "value": task_id, "url": "https://example.com"}]
            )
            ready[task_id].set()
            await ready["b" if task_id == "a" else "a"].wait()
            assert await page.evaluate("localStorage.getItem('test-owner')") == task_id
            assert (
                next(c["value"] for c in await page.context.cookies() if c["name"] == "owner")
                == task_id
            )
            await finish.wait()

    tasks = [asyncio.create_task(worker("a", "red")), asyncio.create_task(worker("b", "blue"))]
    try:
        await asyncio.wait_for(asyncio.gather(*(event.wait() for event in ready.values())), 30)
        assert pages["a"] is not pages["b"]
        assert services["a"] is not services["b"]
        assert services["a"].storage_dir != services["b"].storage_dir
        assert memories["a"]._scope_artifacts_dir != memories["b"]._scope_artifacts_dir
        for session in ("a", "b"):
            await streamer.start(session)
        await asyncio.wait_for(asyncio.gather(*(event.wait() for event in received.values())), 10)
        assert pixels["a"][0] > 200 and pixels["a"][2] < 40
        assert pixels["b"][2] > 200 and pixels["b"][0] < 40
        await streamer.stop("a")
        received["b"].clear()
        await asyncio.wait_for(received["b"].wait(), 5)
    finally:
        finish.set()
        for event in ready.values():
            event.set()
        try:
            await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=False), 15)
        finally:
            await streamer.stop()
    assert active_task_scope("a") is None and active_task_scope("b") is None
    assert pages["a"].is_closed() and pages["b"].is_closed()
