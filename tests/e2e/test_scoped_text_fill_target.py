"""Real DOM review preparation without dispatching a fill or a click."""
from __future__ import annotations

import os
import secrets
import time
from unittest.mock import AsyncMock

import httpx
import pytest
from playwright.async_api import async_playwright

from aria.adapters.browser.adapter import BrowserAdapter
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.api.main import app
from aria.config import get_settings
from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state
from aria.core.hand.capability import Capability, ExecutionContext
from aria.core.hand.guards.domain_guard import RuntimeDomainGuard
from aria.core.hand.guards.reviewed_fill_readiness import get_reviewed_fill_readiness
from aria.core.hand.guards.scoped_action_approval import REVIEW_KIND, get_scoped_action_approvals
from aria.core.hand.guards.scoped_text_fill_target import get_ready_text_fill, prepare_text_fill
from aria.core.policy_wall import domain_override_store as domains
from aria.core.safety.domain_policy import DomainPolicy
from aria.core.task_scope import task_runtime_scope
from aria.models.events import EventType


@pytest.mark.e2e
async def test_real_prepared_text_fill_binds_identity_without_dispatch(skip_if_not_e2e, monkeypatch, tmp_path):
    url = "https://fixture.example/"
    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    allowlist, denylist = tmp_path / "allowlist.yml", tmp_path / "denylist.yml"
    allowlist.write_text("job_apply:\n  allowed: [fixture.example]\n")
    denylist.write_text("domains: [denied.example]\n")
    monkeypatch.setattr(get_settings().policy_wall.allowlist, "domains", ["fixture.example"])
    policy = DomainPolicy(allowlist_path=str(allowlist), denylist_path=str(denylist))
    store = InMemoryStateStore()
    await store.set_session_state("target-review", {"owner_id": "alice"})
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.api.routes.hitl.get_state_store", AsyncMock(return_value=store))
    tokens = {name: secrets.token_urlsafe(32) for name in ("alice", "bob")}
    monkeypatch.setattr(get_settings().api.auth, "tokens", tokens)
    async with async_playwright() as pw:
        opts = {"headless": True, "args": ["--disable-background-networking", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND"]}
        if os.getenv("ARIA_TEST_CHROMIUM_EXECUTABLE"):
            opts["executable_path"] = os.environ["ARIA_TEST_CHROMIUM_EXECUTABLE"]
        browser = await pw.chromium.launch(**opts)
        try:
            async with task_runtime_scope("target-review", "alice"):
                adapter = BrowserAdapter()
                adapter._browser = browser
                context = await adapter._new_context(viewport={"width": 800, "height": 600})
                try:
                    page = await context.new_page()
                    adapter._page = page
                    adapter._runtime_domain_guard = RuntimeDomainGuard(policy)
                    async def fixture(route):
                        if route.request.url == url:
                            await route.fulfill(status=200, content_type="text/html", body="""<!doctype html><html><body>
                            <label for='name'>Name</label><input id='name' type='text' value='original'>
                            <label for='dupe1'>Duplicate</label><input id='dupe1'><label for='dupe2'>Duplicate</label><input id='dupe2'>
                            <label for='pass'>Password</label><input id='pass' type='password'>
                            <label for='secret'>One-time code</label><input id='secret' autocomplete='one-time-code'>
                            <label for='readonly'>Readonly</label><input id='readonly' readonly>
                            <label for='hidden'>Hidden</label><input id='hidden' hidden>
                            <form action='https://other.example/collect'><label for='cross'>Cross</label><input id='cross'></form>
                            <script>window.inputs=0;document.querySelector('#name').addEventListener('input',()=>window.inputs++);</script>
                            </body></html>""")
                        else:
                            await route.abort()
                    await page.route("**/*", fixture)
                    await page.goto(url)
                    ctx = ExecutionContext(session_id="target-review", step_id="step", domain="job_apply")
                    for label in ("Duplicate", "Password", "One-time code", "Readonly", "Hidden", "Cross", "Missing"):
                        with pytest.raises((ValueError, RuntimeError)):
                            await prepare_text_fill(adapter, context=ctx, label=label, value="synthetic input")
                    prepared = await prepare_text_fill(adapter, context=ctx, label="Name", value="synthetic input")
                    try:
                        assert await prepared.private_preview() == {"field": "Name", "value": "synthetic input", "url": url}
                        challenge = await prepared.issue()
                        assert "synthetic input" not in str(challenge) and "synthetic input" not in repr(prepared)
                        state = create_initial_state(session_id="target-review", user_id="alice", goal="Test", domain="jobs")
                        state["hitl_request"] = HITLRequest(request_id="old", reason=REVIEW_KIND, context=challenge, timeout_seconds=10)
                        node = HITLNode(poll_interval=0.01)
                        async def event(event_type, payload):
                            if event_type == EventType.HUMAN_ACTION_RECEIVED:
                                rid = payload["request_id"]
                                assert "synthetic input" not in str(payload)
                                assert not await submit_hitl_response("target-review", {"action": "approve", "request_id": rid}, principal_id="bob")
                                assert not await submit_hitl_response("target-review", {"action": "approve", "request_id": rid, "scoped_preview_verified": challenge["scoped_action_binding"]["review_preview_id"]})
                                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                                    path = f"/api/hitl/preview/target-review/{rid}"
                                    assert (await client.get(path)).status_code == 401
                                    assert (await client.get(path, headers={"X-API-Key": tokens["bob"]})).status_code == 404
                                    assert (await client.get("/api/hitl/preview/target-review/old", headers={"X-API-Key": tokens["alice"]})).status_code == 404
                                    preview = await client.get(path, headers={"X-API-Key": tokens["alice"]})
                                    assert preview.status_code == 200 and "no-store" in preview.headers["Cache-Control"]
                                    raw = preview.json()
                                    assert (raw["url"], raw["field"], raw["value"]) == (url, "Name", "synthetic input")
                                    token = raw["review_token"]
                                    assert not await submit_hitl_response("target-review", {"action": "approve", "request_id": rid, "review_token": "wrong"})
                                    assert await submit_hitl_response("target-review", {"action": "approve", "request_id": rid, "review_token": token})
                                    saved = await store.get_session_state("hitl:target-review")
                                    assert token not in str(saved) and "synthetic input" not in str(saved)
                                    assert saved["response"]["scoped_preview_verified"] == challenge["scoped_action_binding"]["review_preview_id"]
                                    assert (await client.get(path, headers={"X-API-Key": tokens["alice"]})).status_code == 404
                        monkeypatch.setattr(node, "_emit_event", event)
                        update = await node(state)
                        assert update["task_status"] == TaskStatus.EXECUTING
                        request_id = update["resume_directive"]["nonce"]
                        kwargs = {"step_id": "step", "label": "Name", "value": "synthetic input"}
                        assert not await prepared.ready(store, "old", **kwargs)
                        assert await get_ready_text_fill(store, request_id, **kwargs) is prepared
                        assert await prepared.ready(store, request_id, **kwargs)
                        assert await get_reviewed_fill_readiness(request_id, step_id="step") is None  # no lease
                        assert await prepared.ready(store, request_id, **kwargs)
                        assert not await prepared.ready(store, request_id, **{**kwargs, "value": "changed"})
                        assert "scoped_action_consumed" not in await store.get_session_state("hitl:target-review")
                        # Readiness is advisory only. Even after an approved challenge, generic dispatch remains blocked.
                        result = await adapter.execute(Capability.WEB_FILL, {"selector": "Name", "value": "synthetic input"}, ExecutionContext(session_id="target-review", step_id="step"))
                        assert not result.success and result.data["error_code"] == "HAND_SIDE_EFFECT_REQUIRES_HITL"
                        assert await page.locator("#name").input_value() == "original"
                        assert await page.evaluate("window.inputs") == 0
                        # A revoked host stops even a physically unchanged target.
                        monkeypatch.setattr(get_settings().policy_wall.allowlist, "domains", [])
                        assert not await prepared.ready(store, request_id, **kwargs)
                        monkeypatch.setattr(get_settings().policy_wall.allowlist, "domains", ["fixture.example"])
                        assert await prepared.ready(store, request_id, **kwargs)
                        # Attribute drift and same-label replacement invalidate the exact handle.
                        await page.locator("#name").evaluate("e => e.setAttribute('name','different')")
                        assert not await prepared.ready(store, request_id, **kwargs)
                        await page.locator("#name").evaluate("e => e.removeAttribute('name')")
                        assert await prepared.ready(store, request_id, **kwargs)
                        await page.locator("#name").evaluate("e => e.replaceWith(e.cloneNode(true))")
                        assert not await prepared.ready(store, request_id, **kwargs)
                        assert await page.locator("#name").input_value() == "original"
                    finally:
                        await prepared.close()
                    # A superseded worker-local target cannot expose a stale preview,
                    # even when the previous durable HITL record is still pending.
                    first = await prepare_text_fill(adapter, context=ctx, label="Name", value="first private")
                    first_challenge = await first.issue()
                    with pytest.raises(RuntimeError, match="already_issued"):
                        await first.issue()
                    record = {"owner_id": "alice", "status": "pending", "decision_state": "waiting",
                              "expires_at": time.time() + 30,
                              "request": {"request_id": "first-review", "reason": REVIEW_KIND, "context": first_challenge}}
                    await store.set_session_state("hitl:target-review", record)
                    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                        headers = {"X-API-Key": tokens["alice"]}
                        path = "/api/hitl/preview/target-review/first-review"
                        old = await client.get(path, headers=headers)
                        assert old.status_code == 200 and old.json()["value"] == "first private"
                        token = old.json()["review_token"]
                        second = await prepare_text_fill(adapter, context=ctx, label="Name", value="second private")
                        second_challenge = await second.issue()
                        assert first._closed and await first.private_preview() is None
                        assert (await client.get(path, headers=headers)).status_code == 404
                        assert not await submit_hitl_response("target-review", {"action": "approve", "request_id": "first-review", "review_token": token})
                        # Closing a superseded target cannot remove the newer generation.
                        await first.close()
                        record["request"] = {"request_id": "second-review", "reason": REVIEW_KIND, "context": second_challenge}
                        await store.set_session_state("hitl:target-review", record)
                        path = "/api/hitl/preview/target-review/second-review"
                        assert (await client.get(path, headers=headers)).json()["value"] == "second private"
                        # Another generic challenge supersedes the exact current binding.
                        await get_scoped_action_approvals().issue(step_id="other", capability="web.click", observed_url=url, parameters={})
                        assert (await client.get(path, headers=headers)).status_code == 404
                        assert await second.private_preview() is None
                        await second.close()
                    # Scope cleanup must also drop retained handles and previews without
                    # requiring every caller to remember to dispose them.
                    retained = await prepare_text_fill(adapter, context=ctx, label="Name", value="retained private")
                    await retained.issue()
                    prepared_reload = await prepare_text_fill(adapter, context=ctx, label="Name", value="synthetic input")
                    try:
                        assert await prepared_reload.still_matches(step_id="step", label="Name", value="synthetic input")
                        await page.reload()
                        assert page.url == url
                        assert not await prepared_reload.still_matches(step_id="step", label="Name", value="synthetic input")
                    finally:
                        await prepared_reload.close()
                finally:
                    await context.close()
            assert await prepared.private_preview() is None
            assert retained._closed and await retained.private_preview() is None
        finally:
            await browser.close()
