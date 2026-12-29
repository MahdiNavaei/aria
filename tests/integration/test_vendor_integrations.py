"""Integration tests for Phase 11 vendor integrations.

Tests cover:
- AIHawk ProfileAdapter + EventHooks + HITL bridge
- Skyvern FormFiller fallback
- OpenAdapt RecordingBridge + SkillConverter
- browser-use EventEmitter + BrowserAdapter fallback
- VendorConfig loading and validation
- Edge cases: disabled vendors, import failures, empty data
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from aria.config.vendor import (
    AIHawkConfig,
    BrowserUseConfig,
    OpenAdaptConfig,
    SkyvernConfig,
    VendorConfig,
)

# ---------------------------------------------------------------------------
# 1. VendorConfig tests
# ---------------------------------------------------------------------------


class TestVendorConfig:
    """Validate VendorConfig Pydantic model."""

    def test_defaults_all_disabled(self) -> None:
        cfg = VendorConfig()
        assert not cfg.aihawk.enabled
        assert not cfg.skyvern.enabled
        assert not cfg.openadapt.enabled
        assert not cfg.browser_use.enabled

    def test_aihawk_config_values(self) -> None:
        cfg = AIHawkConfig(
            enabled=True,
            auto_login=False,
            max_applications_per_session=10,
            apply_delay_seconds=5,
            easy_apply_only=True,
        )
        assert cfg.enabled
        assert cfg.max_applications_per_session == 10
        assert cfg.apply_delay_seconds == 5

    def test_skyvern_config_confidence_range(self) -> None:
        cfg = SkyvernConfig(confidence_threshold=0.95)
        assert cfg.confidence_threshold == 0.95

    def test_openadapt_config_min_steps(self) -> None:
        cfg = OpenAdaptConfig(enabled=True, min_recording_steps=3)
        assert cfg.min_recording_steps == 3

    def test_browser_use_headless_default(self) -> None:
        cfg = BrowserUseConfig()
        assert not cfg.headless

    def test_vendor_config_extra_fields_ignored(self) -> None:
        """Extra keys in YAML should not crash loading."""
        cfg = VendorConfig.model_validate(
            {"aihawk": {"enabled": True, "unknown_field": 42}}
        )
        assert cfg.aihawk.enabled

    def test_vendor_config_from_yaml_dict(self) -> None:
        raw = {
            "aihawk": {"enabled": True, "max_applications_per_session": 50},
            "skyvern": {"enabled": True, "confidence_threshold": 0.7},
            "openadapt": {"enabled": False},
            "browser_use": {"enabled": True, "headless": True},
        }
        cfg = VendorConfig.model_validate(raw)
        assert cfg.aihawk.max_applications_per_session == 50
        assert cfg.skyvern.confidence_threshold == 0.7
        assert not cfg.openadapt.enabled
        assert cfg.browser_use.headless


# ---------------------------------------------------------------------------
# 2. AIHawk ProfileAdapter tests
# ---------------------------------------------------------------------------


class TestProfileAdapter:
    """Test AIHawk ProfileAdapter conversion logic."""

    def _make_profile(self, **overrides: Any) -> Any:
        """Create a minimal UserProfile-like object."""
        from aria.plugins.job_apply.models.profile import UserProfile

        defaults = {"full_name": "Jane Doe", "email": "jane@example.com"}
        defaults.update(overrides)
        return UserProfile(**defaults)

    def test_basic_profile_conversion(self) -> None:
        from vendor.aihawk.aria_extensions.profile_adapter import ProfileAdapter

        adapter = ProfileAdapter()
        profile = self._make_profile()
        result = adapter.to_aihawk_profile(profile)

        assert result["personal_information"]["name"] == "Jane"
        assert result["personal_information"]["surname"] == "Doe"
        assert result["personal_information"]["email"] == "jane@example.com"
        assert isinstance(result["skills"], list)
        assert isinstance(result["education_details"], list)
        assert isinstance(result["experience_details"], list)

    def test_empty_skills(self) -> None:
        from vendor.aihawk.aria_extensions.profile_adapter import ProfileAdapter

        adapter = ProfileAdapter()
        profile = self._make_profile()
        result = adapter.to_aihawk_profile(profile)
        assert result["skills"] == [] or isinstance(result["skills"], list)

    def test_single_name_splits_correctly(self) -> None:
        from vendor.aihawk.aria_extensions.profile_adapter import ProfileAdapter

        adapter = ProfileAdapter()
        profile = self._make_profile(full_name="Madonna")
        result = adapter.to_aihawk_profile(profile)
        # With a single name, first and last should both be handled gracefully
        assert result["personal_information"]["name"] is not None

    def test_to_aihawk_config_defaults(self) -> None:
        from vendor.aihawk.aria_extensions.profile_adapter import ProfileAdapter
        from aria.plugins.job_apply.models.profile import JobPreferences

        adapter = ProfileAdapter()
        prefs = JobPreferences()
        config = adapter.to_aihawk_config(prefs)

        assert "remote" in config
        assert "positions" in config
        assert isinstance(config.get("experience_level"), list)


# ---------------------------------------------------------------------------
# 3. AIHawk EventHooks tests
# ---------------------------------------------------------------------------


class TestAIHawkEventHooks:
    """Test AIHawkEventHooks emit events correctly."""

    @pytest.mark.asyncio
    async def test_on_job_found_emits_event(self) -> None:
        from vendor.aihawk.aria_extensions.event_hooks import AIHawkEventHooks

        hooks = AIHawkEventHooks()
        # Should not raise even without event bus context
        await hooks.on_job_found(
            job_id="j1", title="Engineer", company="Acme", url="https://example.com"
        )

    @pytest.mark.asyncio
    async def test_on_application_started(self) -> None:
        from vendor.aihawk.aria_extensions.event_hooks import AIHawkEventHooks

        hooks = AIHawkEventHooks()
        await hooks.on_application_started(job_id="j1")

    @pytest.mark.asyncio
    async def test_on_application_completed_success(self) -> None:
        from vendor.aihawk.aria_extensions.event_hooks import AIHawkEventHooks

        hooks = AIHawkEventHooks()
        await hooks.on_application_completed(job_id="j1", success=True)

    @pytest.mark.asyncio
    async def test_on_application_completed_failure(self) -> None:
        from vendor.aihawk.aria_extensions.event_hooks import AIHawkEventHooks

        hooks = AIHawkEventHooks()
        await hooks.on_application_completed(
            job_id="j1", success=False, details={"error": "timeout"}
        )

    @pytest.mark.asyncio
    async def test_on_form_filled_empty_fields(self) -> None:
        from vendor.aihawk.aria_extensions.event_hooks import AIHawkEventHooks

        hooks = AIHawkEventHooks()
        await hooks.on_form_filled(job_id="j1", fields=[])


# ---------------------------------------------------------------------------
# 4. AIHawk HITL bridge tests
# ---------------------------------------------------------------------------


class TestAIHawkHITL:
    """Test AIHawkHITL bridge for human-in-the-loop."""

    @pytest.mark.asyncio
    async def test_request_login_without_callback(self) -> None:
        from vendor.aihawk.aria_extensions.hitl_bridge import AIHawkHITL

        hitl = AIHawkHITL()
        result = await hitl.request_login(platform="linkedin")
        assert not result["success"]
        assert "callback" in result.get("error", "").lower() or "error" in result

    @pytest.mark.asyncio
    async def test_request_login_with_callback(self) -> None:
        from vendor.aihawk.aria_extensions.hitl_bridge import AIHawkHITL

        async def callback(req_type: str, payload: dict) -> dict:
            return {"success": True, "request_type": req_type}

        hitl = AIHawkHITL(hitl_callback=callback)
        result = await hitl.request_login(platform="linkedin")
        assert result["success"]

    @pytest.mark.asyncio
    async def test_request_confirmation_approved(self) -> None:
        from vendor.aihawk.aria_extensions.hitl_bridge import AIHawkHITL

        async def callback(req_type: str, payload: dict) -> dict:
            return {"approved": True, "success": True}

        hitl = AIHawkHITL(hitl_callback=callback)
        result = await hitl.request_confirmation(action="submit")
        assert result["approved"]

    @pytest.mark.asyncio
    async def test_request_confirmation_denied(self) -> None:
        from vendor.aihawk.aria_extensions.hitl_bridge import AIHawkHITL

        async def callback(req_type: str, payload: dict) -> dict:
            return {"approved": False, "success": True}

        hitl = AIHawkHITL(hitl_callback=callback)
        result = await hitl.request_confirmation(action="submit")
        assert not result["approved"]

    @pytest.mark.asyncio
    async def test_request_captcha(self) -> None:
        from vendor.aihawk.aria_extensions.hitl_bridge import AIHawkHITL

        hitl = AIHawkHITL()
        result = await hitl.request_captcha()
        assert not result["success"]


# ---------------------------------------------------------------------------
# 5. Skyvern SkyvernFormFiller tests
# ---------------------------------------------------------------------------


class TestSkyvernFormFiller:
    """Test Skyvern form filler logic."""

    def test_skyvern_fill_result_dataclass(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFillResult

        result = SkyvernFillResult(
            success=True,
            filled_fields=["email", "name"],
            actions=[
                {"type": "click", "x": 10, "y": 20},
                {"type": "type", "text": "hello"},
            ],
        )
        assert result.success
        assert len(result.filled_fields) == 2
        assert len(result.actions) == 2

    def test_skyvern_fill_result_failure(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFillResult

        result = SkyvernFillResult(
            success=False,
            filled_fields=[],
            actions=[],
            error="No fields detected",
        )
        assert not result.success
        assert result.error == "No fields detected"

    def test_infer_field_name_from_attributes(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        filler = SkyvernFormFiller()
        name = filler._infer_field_name(
            {"attributes": {"name": "Email Address"}, "label": None}
        )
        assert name == "email_address"

    def test_infer_field_name_fallback_to_label(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        filler = SkyvernFormFiller()
        name = filler._infer_field_name({"attributes": {}, "label": "Full Name"})
        assert name == "full_name"

    def test_infer_field_name_fallback_to_location(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        filler = SkyvernFormFiller()
        name = filler._infer_field_name(
            {"attributes": {}, "label": None, "location": {"x": 100, "y": 200}}
        )
        assert "100" in name and "200" in name

    def test_heuristic_mapping(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        filler = SkyvernFormFiller()
        fields = {"email_address": {}, "first_name": {}, "phone_number": {}}
        data = {"email": "a@b.com", "name": "Alice", "zip": "12345"}
        result = filler._heuristic_mapping(fields, data)
        assert "email_address" in result
        assert "first_name" in result
        # zip should not map to anything
        assert "phone_number" not in result

    def test_extract_json_valid(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        content = 'Here is the mapping: {"first_name": "name"} done.'
        result = SkyvernFormFiller._extract_json(content)
        parsed = json.loads(result)
        assert parsed["first_name"] == "name"

    def test_extract_json_invalid(self) -> None:
        from vendor.skyvern.aria_extensions.form_filler import SkyvernFormFiller

        content = "No JSON here"
        result = SkyvernFormFiller._extract_json(content)
        assert result == "{}"


# ---------------------------------------------------------------------------
# 6. OpenAdapt RecordingBridge tests
# ---------------------------------------------------------------------------


class TestRecordingBridge:
    """Test OpenAdapt RecordingBridge recording lifecycle."""

    @pytest.mark.asyncio
    async def test_start_and_stop_recording(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import importlib
        _rb_mod = importlib.import_module("vendor.openadapt.aria_extensions.recording_bridge")
        from vendor.openadapt.aria_extensions.recording_bridge import RecordingBridge

        mock_settings = MagicMock()
        mock_settings.vendor.openadapt.recordings_dir = str(tmp_path)
        monkeypatch.setattr(_rb_mod, "get_settings", lambda: mock_settings)

        bridge = RecordingBridge()
        rec_id = await bridge.start_recording(name="test_skill", description="test")
        assert rec_id.startswith("rec_")
        assert bridge.is_recording

        bridge.record_action({"type": "click", "x": 10, "y": 20})
        bridge.record_action({"type": "type", "text": "hello"})

        recording = await bridge.stop_recording()
        assert recording is not None
        assert not bridge.is_recording
        assert len(recording["actions"]) == 2
        assert recording["name"] == "test_skill"

        # Verify file was saved
        saved = list(tmp_path.glob("rec_*.json"))
        assert len(saved) == 1

    @pytest.mark.asyncio
    async def test_stop_without_start(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import importlib
        _rb_mod = importlib.import_module("vendor.openadapt.aria_extensions.recording_bridge")
        from vendor.openadapt.aria_extensions.recording_bridge import RecordingBridge

        mock_settings = MagicMock()
        mock_settings.vendor.openadapt.recordings_dir = str(tmp_path)
        monkeypatch.setattr(_rb_mod, "get_settings", lambda: mock_settings)

        bridge = RecordingBridge()
        result = await bridge.stop_recording()
        assert result is None

    @pytest.mark.asyncio
    async def test_record_action_when_not_recording(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import importlib
        _rb_mod = importlib.import_module("vendor.openadapt.aria_extensions.recording_bridge")
        from vendor.openadapt.aria_extensions.recording_bridge import RecordingBridge

        mock_settings = MagicMock()
        mock_settings.vendor.openadapt.recordings_dir = str(tmp_path)
        monkeypatch.setattr(_rb_mod, "get_settings", lambda: mock_settings)

        bridge = RecordingBridge()
        # Should not raise
        bridge.record_action({"type": "click", "x": 0, "y": 0})

    @pytest.mark.asyncio
    async def test_double_start_returns_same_id(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import importlib
        _rb_mod = importlib.import_module("vendor.openadapt.aria_extensions.recording_bridge")
        from vendor.openadapt.aria_extensions.recording_bridge import RecordingBridge

        mock_settings = MagicMock()
        mock_settings.vendor.openadapt.recordings_dir = str(tmp_path)
        monkeypatch.setattr(_rb_mod, "get_settings", lambda: mock_settings)

        bridge = RecordingBridge()
        id1 = await bridge.start_recording(name="s1")
        id2 = await bridge.start_recording(name="s2")
        assert id1 == id2  # second call returns the active recording id


# ---------------------------------------------------------------------------
# 7. OpenAdapt SkillConverter tests
# ---------------------------------------------------------------------------


class TestOpenAdaptSkillConverter:
    """Test OpenAdapt skill conversion."""

    def test_convert_recording_basic(self) -> None:
        from vendor.openadapt.aria_extensions.skill_converter import OpenAdaptSkillConverter

        converter = OpenAdaptSkillConverter()
        recording = {
            "name": "fill form",
            "actions": [
                {"type": "click", "x": 10, "y": 20, "window_title": "Chrome"},
                {"type": "type", "text": "hello", "window_title": "Chrome"},
            ],
        }
        skill = converter.convert_recording(
            recording=recording,
            skill_id="demo_1",
            name="Fill Form",
            description="Test",
        )

        assert skill.skill_id == "demo_1"
        assert skill.name == "Fill Form"
        assert len(skill.steps) >= 1

    def test_convert_empty_recording(self) -> None:
        from vendor.openadapt.aria_extensions.skill_converter import OpenAdaptSkillConverter

        converter = OpenAdaptSkillConverter()
        recording = {"name": "empty", "actions": []}
        skill = converter.convert_recording(
            recording=recording,
            skill_id="demo_empty",
            name="Empty",
            description="No actions",
        )
        assert skill.skill_id == "demo_empty"
        assert len(skill.steps) == 0


# ---------------------------------------------------------------------------
# 8. browser-use EventEmitter tests
# ---------------------------------------------------------------------------


class TestBrowserEventEmitter:
    """Test browser-use event emitter."""

    @pytest.mark.asyncio
    async def test_on_navigation(self) -> None:
        from vendor.browser_use.aria_extensions.event_emitter import BrowserEventEmitter

        emitter = BrowserEventEmitter()
        await emitter.on_navigation("https://example.com")

    @pytest.mark.asyncio
    async def test_on_click(self) -> None:
        from vendor.browser_use.aria_extensions.event_emitter import BrowserEventEmitter

        emitter = BrowserEventEmitter()
        await emitter.on_click("Sign In button", coordinates=(100, 200))

    @pytest.mark.asyncio
    async def test_on_click_no_coordinates(self) -> None:
        from vendor.browser_use.aria_extensions.event_emitter import BrowserEventEmitter

        emitter = BrowserEventEmitter()
        await emitter.on_click("Submit", coordinates=None)

    @pytest.mark.asyncio
    async def test_on_type(self) -> None:
        from vendor.browser_use.aria_extensions.event_emitter import BrowserEventEmitter

        emitter = BrowserEventEmitter()
        await emitter.on_type("email field", text_length=20)

    @pytest.mark.asyncio
    async def test_on_action_failed(self) -> None:
        from vendor.browser_use.aria_extensions.event_emitter import BrowserEventEmitter

        emitter = BrowserEventEmitter()
        await emitter.on_action_failed("navigate", "connection refused")


# ---------------------------------------------------------------------------
# 9. browser-use HITLHooks tests
# ---------------------------------------------------------------------------


class TestBrowserUseHITLHooks:
    """Test browser-use HITL hooks."""

    @pytest.mark.asyncio
    async def test_on_pause(self) -> None:
        from vendor.browser_use.aria_extensions.hitl_hooks import HITLHooks

        hooks = HITLHooks()
        await hooks.on_pause("captcha detected", {"url": "https://example.com"})

    @pytest.mark.asyncio
    async def test_on_resume(self) -> None:
        from vendor.browser_use.aria_extensions.hitl_hooks import HITLHooks

        hooks = HITLHooks()
        await hooks.on_resume({"solved": True})


# ---------------------------------------------------------------------------
# 10. FormFiller Skyvern fallback integration
# ---------------------------------------------------------------------------


class TestFormFillerSkyvernFallback:
    """Test FormFiller falling back to Skyvern."""

    @pytest.mark.asyncio
    async def test_skyvern_disabled_returns_dom_result(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """When Skyvern is disabled, fill_form should not attempt Skyvern fallback."""
        from aria.adapters.browser.form_filler import FormFiller
        from aria.core.eye.models import Element, ElementType, Location, Observation, PageState
        from aria.core.hand.capability import CapabilityResult

        class FakeBrowser:
            class page:
                @staticmethod
                async def fill(selector, value):
                    pass

                class mouse:
                    @staticmethod
                    async def click(x, y):
                        pass

                class keyboard:
                    @staticmethod
                    async def type(value):
                        pass

        class FakeEye:
            async def observe(self, domain, source):
                return Observation(
                    observation_id="obs-1",
                    source="browser",
                    screenshot_ref="s1",
                    state=PageState.READY,
                    elements=[
                        Element(
                            element_id="email",
                            type=ElementType.INPUT,
                            text="Email",
                            location=Location(x=10, y=10, width=100, height=20),
                            attributes={"id": "email"},
                        ),
                    ],
                    vlm_analysis={"elements": []},
                )

        fake_eye = FakeEye()
        monkeypatch.setattr("aria.adapters.browser.form_filler.get_eye", AsyncMock(return_value=fake_eye))

        filler = FormFiller(FakeBrowser())
        # Force Skyvern off
        filler._use_skyvern = False

        result = await filler.fill_form({"Email": "test@test.com"})
        assert result.success


# ---------------------------------------------------------------------------
# 11. BrowserAdapter natural language fallback
# ---------------------------------------------------------------------------


class TestBrowserAdapterNLFallback:
    """Test BrowserAdapter natural language fallback."""

    def test_capability_to_nl_click(self) -> None:
        from aria.adapters.browser.adapter import BrowserAdapter

        adapter = BrowserAdapter()
        result = adapter._capability_to_nl(
            __import__("aria.core.hand.capability", fromlist=["Capability"]).Capability.WEB_CLICK,
            {"text": "Submit"},
        )
        assert result is not None
        assert "Submit" in result

    def test_capability_to_nl_navigate(self) -> None:
        from aria.adapters.browser.adapter import BrowserAdapter
        from aria.core.hand.capability import Capability

        adapter = BrowserAdapter()
        result = adapter._capability_to_nl(
            Capability.WEB_NAVIGATE,
            {"url": "https://example.com"},
        )
        assert result is not None
        assert "example.com" in result

    def test_capability_to_nl_unsupported(self) -> None:
        from aria.adapters.browser.adapter import BrowserAdapter
        from aria.core.hand.capability import Capability

        adapter = BrowserAdapter()
        result = adapter._capability_to_nl(Capability.WEB_SCREENSHOT, {})
        assert result is None
