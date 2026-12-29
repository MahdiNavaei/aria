import os

import pytest

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, ExecutionContext


@pytest.mark.asyncio
async def test_browser_smoke_extracts_title() -> None:
    # Prefer headless for deterministic CI runs.
    os.environ.setdefault("BROWSER_HEADLESS", "true")

    adapter = BrowserAdapter()
    await adapter.initialize()
    try:
        ctx = ExecutionContext(session_id="smoke", domain="smoke")
        nav = await adapter.execute(
            Capability.WEB_NAVIGATE,
            {"url": "https://example.com"},
            ctx,
        )
        assert nav.success

        title = await adapter.execute(
            Capability.WEB_EXTRACT,
            {"mode": "title"},
            ctx,
        )
        assert title.success
        assert "Example Domain" in str((title.data or {}).get("title", ""))
    finally:
        await adapter.cleanup()

