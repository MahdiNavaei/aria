from __future__ import annotations

import pytest

from aria.adapters.browser.adapter import BrowserAdapter
from aria.config import get_settings
from aria.core.hand.capability import Capability, ExecutionContext


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hand_runtime_domain_guard_blocks_out_of_domain_redirect(
    skip_if_not_e2e,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings().hand.browser, "headless", True)
    adapter = BrowserAdapter()
    try:
        await adapter.initialize()
        assert adapter.page is not None
        intercepted: list[str] = []

        async def route_fixture(route) -> None:
            url = route.request.url
            intercepted.append(url)
            if url in {"https://example.com/", "https://example.org/forbidden"}:
                await route.fulfill(status=200, content_type="text/html", body="<html><body>Fixture</body></html>")
            else:
                await route.abort()

        # Exercise a real browser with deterministic intercepted documents.
        # The observed anchor is checked before invoking the browser click.
        # This is not a general network sandbox or DNS/redirect guarantee.
        await adapter.page.route("**/*", route_fixture)
        context = ExecutionContext(
            session_id="e2e-hand-domain-guard",
            domain="job_apply",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": ["example.com"],
                "domain_scope_source": "user_goal",
            },
        )
        nav = await adapter.execute(Capability.WEB_NAVIGATE, {"url": "https://example.com/"}, context)
        assert nav.success is True
        assert adapter.page is not None
        await adapter.page.set_content(
            "<html><body><a href='https://example.org/forbidden'>Go outside domain</a></body></html>",
        )

        click = await adapter.execute(Capability.WEB_CLICK, {"text": "Go outside domain"}, context)
        assert click.success is False
        assert isinstance(click.data, dict)
        assert click.data.get("safety_decision") in {"block", "require_human"}
        assert click.data.get("error_code") in {
            "runtime_domain_blocked",
            "runtime_domain_requires_human",
            "runtime_destination_blocked",
        }
        assert isinstance(click.data.get("current_url"), str)
        assert "https://example.com/" in intercepted
        assert "https://example.org/forbidden" not in intercepted
        assert adapter.page.url == "https://example.com/"
    finally:
        await adapter.cleanup()
