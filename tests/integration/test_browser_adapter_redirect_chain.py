from __future__ import annotations

from contextlib import asynccontextmanager

import pytest

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, ExecutionContext


class _FakeLocator:
    def __init__(self, page, target_url: str) -> None:  # noqa: ANN001
        self._page = page
        self._target_url = target_url
        self.first = self

    async def count(self) -> int:
        return 1

    async def click(self, timeout: int = 0) -> None:  # noqa: ARG002
        self._page.url = self._target_url
        for cb in self._page.navigation_callbacks:
            cb(type("Frame", (), {"url": self._target_url})())


class _FakePage:
    def __init__(self) -> None:
        self.url = "https://example.com/start"
        self.navigation_callbacks = []

    def on(self, event: str, cb):  # noqa: ANN001
        if event == "framenavigated":
            self.navigation_callbacks.append(cb)
        return None

    @asynccontextmanager
    async def expect_navigation(self, timeout: int = 0, wait_until: str = "domcontentloaded"):  # noqa: ARG002
        yield None

    def get_by_role(self, role: str, name: str, exact: bool = False):  # noqa: ANN001, ARG002
        if role in {"button", "link"} and name == "Next":
            return _FakeLocator(self, "https://example.com/next")
        return _FakeLocator(self, self.url)

    def get_by_text(self, text: str, exact: bool = False):  # noqa: ANN001, ARG002
        if text == "Next":
            return _FakeLocator(self, "https://example.com/next")
        return _FakeLocator(self, self.url)

    async def title(self) -> str:
        return "Example"


@pytest.mark.asyncio
async def test_browser_adapter_tracks_redirect_chain_from_page_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adapter = BrowserAdapter()
    adapter._page = _FakePage()
    adapter._attach_navigation_watcher()  # noqa: SLF001

    async def _fake_emit(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "evt-id"

    async def _fake_ensure() -> bool:
        return True

    monkeypatch.setattr(adapter, "_emit_event", _fake_emit)
    monkeypatch.setattr(adapter, "_ensure_page_ready", _fake_ensure)

    context = ExecutionContext(
        session_id="sess-redirect-chain",
        domain="job_apply",
        metadata={
            "goal_domain": "job_apply",
            "approved_domains": ["example.com"],
            "domain_scope_source": "user_goal",
        },
    )
    result = await adapter.execute(Capability.WEB_CLICK, {"text": "Next"}, context)

    assert result.success is True
    assert isinstance(result.data, dict)
    assert result.data.get("current_url") == "https://example.com/next"
    assert result.data.get("redirect_chain") == [
        "https://example.com/start",
        "https://example.com/next",
    ]
