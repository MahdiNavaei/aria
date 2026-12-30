"""Exercise the browser dispatch boundary on real, network-intercepted DOMs."""
from __future__ import annotations

import asyncio
import os

import pytest
from playwright.async_api import async_playwright

from aria.adapters.browser.adapter import BrowserAdapter
from aria.adapters.browser.form_filler import FormFiller
from aria.config import get_settings
from aria.core.hand.capability import Capability, ExecutionContext
from aria.core.hand.guards.domain_guard import RuntimeDomainGuard
from aria.core.policy_wall import domain_override_store as domains
from aria.core.safety.domain_policy import DomainPolicy
from aria.core.task_scope import task_runtime_scope


@pytest.mark.e2e
async def test_real_scoped_browser_rejects_unreviewed_mutation_and_foreign_page(skip_if_not_e2e, monkeypatch, tmp_path):
    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    allowlist, denylist = tmp_path / "allowlist.yml", tmp_path / "denylist.yml"
    allowlist.write_text("job_apply:\n  allowed: [fixture.example]\n")
    denylist.write_text("domains: [denied.example]\n")
    monkeypatch.setattr(get_settings().policy_wall.allowlist, "domains", ["fixture.example"])
    policy = DomainPolicy(allowlist_path=str(allowlist), denylist_path=str(denylist))
    url = "https://fixture.example/"
    requests = []
    adapters = {}
    ready = {"alice": asyncio.Event(), "bob": asyncio.Event()}

    async with async_playwright() as pw:
        opts = {"headless": True, "args": ["--disable-background-networking", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND"]}
        if os.getenv("ARIA_TEST_CHROMIUM_EXECUTABLE"):
            opts["executable_path"] = os.environ["ARIA_TEST_CHROMIUM_EXECUTABLE"]
        browser = await pw.chromium.launch(**opts)
        try:
            async def worker(owner):
                session = f"review-{owner}"
                async with task_runtime_scope(session, owner):
                    adapter = BrowserAdapter()
                    adapters[owner] = adapter
                    adapter._browser = browser
                    adapter._runtime_domain_guard = RuntimeDomainGuard(policy)
                    context = await adapter._new_context(viewport={"width": 800, "height": 600})
                    try:
                        page = await context.new_page()
                        adapter._page = page

                        async def fixture(route):
                            requests.append((owner, route.request.url))
                            if route.request.url == url:
                                await route.fulfill(status=200, content_type="text/html", body=f"""<html><title>{owner}</title><body>
                                <label for='name'>Name</label><input id='name' value='{owner}'>
                                <button onclick='window.clicks += 1'>Commit</button>
                                <script>window.clicks=0;window.inputs=0;document.querySelector('input').addEventListener('input',()=>window.inputs++);</script>
                                </body></html>""")
                            else:
                                await route.abort()

                        await page.route("**/*", fixture)
                        await page.goto(url)
                        ctx = ExecutionContext(session_id=session, step_id="exact", domain="job_apply", metadata={
                            "phase2_approved": True, "automation_mode": True,
                        })
                        ready[owner].set()
                        other = "bob" if owner == "alice" else "alice"
                        await ready[other].wait()
                        assert adapters[other].page is None
                        assert await adapters[other].get_current_url() is None
                        assert not (await adapters[other].execute(Capability.WEB_EXTRACT, {"mode": "title"}, ctx)).success
                        result = await adapter.execute(Capability.WEB_EXTRACT, {"mode": "title"}, ctx)
                        assert result.success and result.data["title"] == owner
                        assert not (await adapter.execute(Capability.WEB_CLICK, {"text": "Commit"}, ctx)).success
                        assert not (await adapter.execute(Capability.WEB_FILL, {"selector": "Name", "value": "unauthorized"}, ctx)).success
                        assert not (await FormFiller(adapter).fill_with_vision("Name", "unauthorized")).success
                        assert await page.locator("#name").input_value() == owner
                        assert await page.evaluate("[window.clicks,window.inputs]") == [0, 0]
                    finally:
                        await context.close()
            await asyncio.wait_for(asyncio.gather(worker("alice"), worker("bob")), timeout=20)
            assert all(adapter.page is None for adapter in adapters.values())
            assert {(owner, dest) for owner, dest in requests if dest == url} == {("alice", url), ("bob", url)}
        finally:
            await browser.close()
