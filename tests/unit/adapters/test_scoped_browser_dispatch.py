"""No unreviewed browser effects or retained-page access through adapter entry points."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, CapabilityResult, ExecutionContext
from aria.core.task_scope import task_runtime_scope


async def test_scoped_direct_browser_dispatch_denied_before_init_and_events(monkeypatch):
    async with task_runtime_scope("browser-scope", "alice"):
        adapter = BrowserAdapter()
        ensure = AsyncMock()
        emit = AsyncMock()
        click = AsyncMock()
        monkeypatch.setattr(adapter, "_ensure_page_ready", ensure)
        monkeypatch.setattr(adapter, "_emit_event", emit)
        monkeypatch.setattr(adapter, "_click", click)
        context = ExecutionContext(session_id="browser-scope", step_id="step", metadata={
            "phase2_approved": True, "judge_approved": True, "automation_mode": True,
            "scoped_action_binding": {"forged": True},
        })
        for capability in (Capability.WEB_CLICK, Capability.WEB_FILL, Capability.WEB_SELECT,
                           Capability.WEB_UPLOAD, Capability.WEB_AGENT):
            for run in (adapter.execute, adapter._execute_capability):
                result = await run(capability, {"value": "private-value"}, context)
                assert not result.success and result.data["error_code"] == "HAND_SIDE_EFFECT_REQUIRES_HITL"
        # The internal autonomous delegate cannot bypass the scoped gate either.
        agent_result = await adapter._agent({"instruction": "private"}, context)
        assert not agent_result.success
        ensure.assert_not_awaited()
        emit.assert_not_awaited()
        click.assert_not_awaited()


async def test_scoped_direct_read_checks_actual_url_and_redacts_emitted_inputs(monkeypatch):
    async with task_runtime_scope("browser-read", "alice"):
        adapter = BrowserAdapter()
        adapter._page = SimpleNamespace(url="https://blocked.example/path")
        context = ExecutionContext(session_id="browser-read", step_id="read")
        read = AsyncMock(return_value=CapabilityResult.ok({"text": "visible"}))
        events = AsyncMock()
        monkeypatch.setattr(adapter, "_extract", read)
        monkeypatch.setattr(adapter, "_ensure_page_ready", AsyncMock(return_value=True))
        monkeypatch.setattr(adapter, "_emit_event", events)
        policy = Mock(return_value=CapabilityResult.fail("denied", data={"safety_decision": "block"}))
        monkeypatch.setattr(adapter, "_destination_policy_failure", policy)
        denied = await adapter.execute(Capability.WEB_EXTRACT, {"text": "private-query"}, context)
        assert not denied.success
        assert policy.call_args.args[0] == "https://blocked.example/path"
        read.assert_not_awaited()
        assert events.await_args_list[0].args[2] == {"parameters_redacted": True}
        assert "private-query" not in str(events.await_args_list)
        policy.return_value = None
        adapter._page.url = "https://approved.example/"
        allowed = await adapter.execute(Capability.WEB_EXTRACT, {"text": "private-query"}, context)
        assert allowed.success and allowed.data["text"] == "visible"
        read.assert_awaited_once()
        assert await adapter.get_current_url() == "https://approved.example/"
        assert adapter.page is not None
        wrong_session = ExecutionContext(session_id="foreign")
        invalid = await adapter.execute(Capability.WEB_EXTRACT, {}, wrong_session)
        assert not invalid.success and invalid.data["error_code"] == "task_scope_invalid"
    # A retained scoped adapter must not leak the page when the context is gone.
    assert adapter.page is None and await adapter.get_current_url() is None
    assert not (await adapter.execute(Capability.WEB_EXTRACT, {}, context)).success
    async with task_runtime_scope("browser-other", "bob"):
        assert adapter.page is None and await adapter.get_current_url() is None
        assert not (await adapter.execute(Capability.WEB_EXTRACT, {}, ExecutionContext(session_id="browser-other"))).success


async def test_batch_form_filler_never_observes_or_sends_profile_in_scoped_tasks(monkeypatch):
    from aria.adapters.browser.form_filler import FormFiller

    eye = AsyncMock()
    skyvern = AsyncMock()
    monkeypatch.setattr("aria.adapters.browser.form_filler.get_eye", eye)
    monkeypatch.setattr("aria.adapters.browser.form_filler.get_skyvern_filler", skyvern, raising=False)
    legacy = FormFiller(SimpleNamespace(page=object()))
    async with task_runtime_scope("form-scope", "alice"):
        owned = FormFiller(BrowserAdapter())
        for filler in (legacy, owned):
            for result in (
                await filler.fill_form({"private": "data"}),
                await filler.fill_from_profile({"private": "data"}),
                await filler.fill_with_vision("Name", "private"),
                await filler._fill_with_skyvern("reference", {"private": "data"}, {}),
            ):
                assert not result.success and result.data["error_code"] == "HAND_SIDE_EFFECT_REQUIRES_HITL"
    assert not (await owned.fill_form({"private": "data"})).success
    eye.assert_not_awaited()
    skyvern.assert_not_awaited()


async def test_retained_hand_cannot_reinitialize_or_expose_other_scope(monkeypatch):
    from aria.core.hand.hand import Hand

    async with task_runtime_scope("hand-owner", "alice"):
        hand = Hand()
        browser = BrowserAdapter()
        hand.register_adapter(browser)
        assert hand.browser_adapter is browser
        assert not (await hand.execute("web.extract", {}, {"session_id": "wrong"})).success
    assert hand.browser_adapter is None and hand.get_adapter(Capability.WEB_EXTRACT) is None
    assert not (await hand.execute("web.extract", {}, {"session_id": "hand-owner"})).success
    async with task_runtime_scope("hand-other", "bob"):
        assert hand.browser_adapter is None
        assert not (await hand.execute("web.extract", {}, {"session_id": "hand-other"})).success


async def test_scoped_read_losing_destination_authority_discards_extracted_content(monkeypatch):
    async with task_runtime_scope("read-race", "alice"):
        adapter = BrowserAdapter()
        adapter._page = SimpleNamespace(url="https://allowed.example/")
        monkeypatch.setattr(adapter, "_ensure_page_ready", AsyncMock(return_value=True))
        monkeypatch.setattr(adapter, "_emit_event", AsyncMock())

        def policy(url, *_args):
            if "blocked" in url:
                return CapabilityResult.fail("denied", data={"safety_decision": "block", "error_code": "runtime_domain_blocked"})
            return None

        async def extract(_parameters):
            adapter._page.url = "https://blocked.example/"
            return CapabilityResult.ok({"text": "unauthorized page private content", "screenshot_ref": "private"})

        monkeypatch.setattr(adapter, "_destination_policy_failure", policy)
        monkeypatch.setattr(adapter, "_extract", extract)
        result = await adapter.execute(Capability.WEB_EXTRACT, {}, ExecutionContext(session_id="read-race"))
        assert not result.success and result.data["error_code"] == "runtime_domain_blocked"
        assert "private" not in result.model_dump_json()
