import pytest


class _FakeBrowser:
    pass


class _FakeChromium:
    def __init__(self, launch_fn):
        self._launch_fn = launch_fn

    async def launch(self, **kwargs):
        return await self._launch_fn(kwargs)


class _FakePlaywright:
    def __init__(self, launch_fn):
        self.chromium = _FakeChromium(launch_fn)


@pytest.mark.asyncio
async def test_launch_fallback_uses_chrome_channel(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.adapters.browser.adapter import BrowserAdapter

    calls: list[dict] = []
    emitted: list[dict] = []
    browser = _FakeBrowser()

    async def launch_fn(kwargs: dict) -> _FakeBrowser:
        calls.append(dict(kwargs))
        if kwargs.get("channel") == "chrome":
            return browser
        raise RuntimeError("launch failed")

    adapter = BrowserAdapter()
    adapter._playwright = _FakePlaywright(launch_fn)

    async def fake_emit(event_type, payload):  # noqa: ANN001
        emitted.append({"event_type": str(event_type), "payload": payload})

    monkeypatch.setattr("aria.adapters.browser.adapter.EventEmitter.emit", fake_emit)
    monkeypatch.setattr(adapter, "_system_browser_executables", lambda: [])

    result = await adapter._launch_browser_with_fallback(headless=True, slow_mo=0)
    assert result is browser
    assert calls[0].get("channel") is None
    assert calls[1].get("channel") == "chrome"

    assert any(
        isinstance(item.get("payload"), dict)
        and item["payload"].get("code") == "browser_launch_failure"
        and item["payload"].get("context", {}).get("chosen_fallback") == "channel=chrome"
        for item in emitted
    )


@pytest.mark.asyncio
async def test_launch_prefer_system_starts_with_chrome(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.adapters.browser.adapter import BrowserAdapter

    calls: list[dict] = []
    browser = _FakeBrowser()

    async def launch_fn(kwargs: dict) -> _FakeBrowser:
        calls.append(dict(kwargs))
        if kwargs.get("channel") == "chrome":
            return browser
        raise RuntimeError("launch failed")

    adapter = BrowserAdapter()
    adapter._playwright = _FakePlaywright(launch_fn)

    monkeypatch.setattr(adapter, "_system_browser_executables", lambda: [])

    result = await adapter._launch_browser_with_fallback(headless=True, slow_mo=0, prefer_system=True)
    assert result is browser
    assert calls and calls[0].get("channel") == "chrome"

