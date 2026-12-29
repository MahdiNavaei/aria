from __future__ import annotations

import pytest

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, ExecutionContext


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_hand_runtime_domain_guard_blocks_out_of_domain_redirect(
    skip_if_not_e2e,  # noqa: ARG001
) -> None:
    adapter = BrowserAdapter()
    await adapter.initialize()
    try:
        context = ExecutionContext(
            session_id="e2e-hand-domain-guard",
            domain="job_apply",
            metadata={
                "goal_domain": "job_apply",
                "approved_domains": ["example.com"],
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
    finally:
        await adapter.cleanup()
