from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest

from aria.core.hand.capability import CapabilityResult
from aria.core.user_context.schema import (
    Experience as CoreExperience,
    Location as CoreLocation,
    RemotePreference,
    Skill as CoreSkill,
    UserProfile as CoreUserProfile,
)
from aria.plugins.job_apply.models.job import Job
from aria.plugins.job_apply.models.profile import UserProfile
from aria.plugins.job_apply.service import JobApplyService


def test_split_profile_name_handles_empty() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="   ", email="test@example.com")
    first_name, last_name = service._split_profile_name()
    assert first_name == ""
    assert last_name == ""


def test_split_profile_name_handles_single_token() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="Madonna", email="test@example.com")
    first_name, last_name = service._split_profile_name()
    assert first_name == "Madonna"
    assert last_name == ""


def test_split_profile_name_handles_multi_token() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="Ada Lovelace Byron", email="test@example.com")
    first_name, last_name = service._split_profile_name()
    assert first_name == "Ada"
    assert last_name == "Lovelace Byron"


def test_core_profile_to_plugin_converts_experience_and_preferences() -> None:
    core = CoreUserProfile(
        profile_id="p1",
        user_id="u1",
        display_name="Test Candidate",
        email="test-candidate@example.com",
        skills=[CoreSkill(name="Python"), CoreSkill(name="FastAPI")],
        experience=[
            CoreExperience(
                company="Example Co",
                title="Senior AI Engineer",
                start_date="2020-01",
                end_date=None,
                skills_used=["Python", "LLM"],
            ),
        ],
        location=CoreLocation(
            city="Berlin",
            country="Germany",
            acceptable_locations=["Berlin", "Munich"],
            remote_preference=RemotePreference.REMOTE_ONLY,
        ),
    )

    plugin = JobApplyService._core_profile_to_plugin(core)
    assert plugin.full_name == "Test Candidate"
    assert plugin.email == "test-candidate@example.com"
    assert len(plugin.experiences) == 1
    assert plugin.experiences[0].start_date == date(2020, 1, 1)
    assert plugin.preferences.remote_ok is True
    assert plugin.preferences.on_site_ok is False
    assert "Berlin" in plugin.preferences.locations


@pytest.mark.asyncio
async def test_initialize_falls_back_to_user_context_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    profile_from_context = UserProfile(full_name="Fallback User", email="fallback@example.com")

    class _FakeProfileManager:
        def __init__(self, _path):  # noqa: ANN001
            self.saved_profile = None

        def get_profile(self, _user_id: str):  # noqa: ANN001
            return None

        def save_profile(self, profile: UserProfile, _user_id: str) -> None:  # noqa: ANN001
            self.saved_profile = profile

    class _FakeHand:
        browser_adapter = object()

    async def _fake_get_hand() -> _FakeHand:
        return _FakeHand()

    async def _fake_load_profile_from_user_context(self) -> UserProfile:  # noqa: ANN001
        return profile_from_context

    monkeypatch.setattr("aria.plugins.job_apply.service.ProfileManager", _FakeProfileManager)
    monkeypatch.setattr("aria.plugins.job_apply.service.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.plugins.job_apply.service.FormFiller", lambda _browser: object())
    monkeypatch.setattr(
        JobApplyService,
        "_load_profile_from_user_context",
        _fake_load_profile_from_user_context,
    )

    service = JobApplyService(user_id="fallback_user")
    await service.initialize()

    assert service._profile is not None
    assert service._profile.email == "fallback@example.com"
    assert service._matcher is not None


@pytest.mark.asyncio
async def test_initialize_recovers_from_invalid_stored_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    profile_from_context = UserProfile(full_name="Recovered User", email="recovered@example.com")

    class _InvalidProfileManager:
        def __init__(self, _path):  # noqa: ANN001
            self.saved_profile = None

        def get_profile(self, _user_id: str):  # noqa: ANN001
            raise ValueError("invalid profile payload")

        def save_profile(self, profile: UserProfile, _user_id: str) -> None:  # noqa: ANN001
            self.saved_profile = profile

    class _FakeHand:
        browser_adapter = object()

    async def _fake_get_hand() -> _FakeHand:
        return _FakeHand()

    async def _fake_load_profile_from_user_context(self) -> UserProfile:  # noqa: ANN001
        return profile_from_context

    monkeypatch.setattr("aria.plugins.job_apply.service.ProfileManager", _InvalidProfileManager)
    monkeypatch.setattr("aria.plugins.job_apply.service.get_hand", _fake_get_hand)
    monkeypatch.setattr("aria.plugins.job_apply.service.FormFiller", lambda _browser: object())
    monkeypatch.setattr(
        JobApplyService,
        "_load_profile_from_user_context",
        _fake_load_profile_from_user_context,
    )

    service = JobApplyService(user_id="invalid_profile_user")
    await service.initialize()

    assert service._profile is not None
    assert service._profile.email == "recovered@example.com"
    assert service._matcher is not None


def test_resolve_profile_storage_dir_avoids_user_context_overlap(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # noqa: ANN001
    service = JobApplyService(user_id="default")
    data_dir = tmp_path / "data"
    settings = SimpleNamespace(
        job_apply=SimpleNamespace(profiles_dir=str(data_dir / "profiles")),
        user_context=SimpleNamespace(storage_path=str(data_dir)),
    )
    monkeypatch.setattr("aria.plugins.job_apply.service.get_settings", lambda: settings)

    resolved = service._resolve_profile_storage_dir()
    assert resolved == data_dir / "job_apply_profiles"


@pytest.mark.asyncio
async def test_apply_generic_fails_when_submit_not_possible() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="Test Candidate", email="test@example.com")

    class _FakeFormFiller:
        async def fill_form(self, _form_data):  # noqa: ANN001
            return CapabilityResult.ok({"filled": ["Email"]})

    class _FakeHand:
        async def execute(self, capability, _params, _context):  # noqa: ANN001
            if capability.value == "web.screenshot":
                return CapabilityResult.ok({"screenshot_ref": "ref-1"})
            return CapabilityResult.fail("not found")

    service._form_filler = _FakeFormFiller()
    service._hand = _FakeHand()

    result = await service._apply_generic(
        Job(url="https://example.org/job/1", title="ML Engineer", company="Acme"),
        session_id="sess-1",
    )
    assert result.success is False
    assert "submit action could not be completed" in (result.error or "")


@pytest.mark.asyncio
async def test_apply_generic_succeeds_when_submit_click_works() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="Test Candidate", email="test@example.com")

    class _FakeFormFiller:
        async def fill_form(self, _form_data):  # noqa: ANN001
            return CapabilityResult.ok({"filled": ["Email"]})

    class _FakeHand:
        async def execute(self, capability, params, _context):  # noqa: ANN001
            if capability.value == "web.screenshot":
                return CapabilityResult.ok({"screenshot_ref": "ref-1"})
            if capability.value == "web.click" and params.get("selector") == "button[type='submit']":
                return CapabilityResult.ok({"clicked": "submit"})
            return CapabilityResult.fail("not found")

    service._form_filler = _FakeFormFiller()
    service._hand = _FakeHand()

    result = await service._apply_generic(
        Job(url="https://example.org/job/2", title="ML Engineer", company="Acme"),
        session_id="sess-2",
    )
    assert result.success is True
    assert result.method == "form_fill_submit"


@pytest.mark.asyncio
async def test_apply_generic_ignores_screenshot_errors() -> None:
    service = JobApplyService(user_id="default")
    service._profile = UserProfile(full_name="Test Candidate", email="test@example.com")

    class _FakeFormFiller:
        async def fill_form(self, _form_data):  # noqa: ANN001
            return CapabilityResult.ok({"filled": ["Email"]})

    class _FakeHand:
        async def execute(self, capability, params, _context):  # noqa: ANN001
            if capability.value == "web.screenshot":
                raise RuntimeError("page closed")
            if capability.value == "web.click" and params.get("selector") == "button[type='submit']":
                return CapabilityResult.ok({"clicked": "submit"})
            return CapabilityResult.fail("not found")

    service._form_filler = _FakeFormFiller()
    service._hand = _FakeHand()

    result = await service._apply_generic(
        Job(url="https://example.org/job/3", title="ML Engineer", company="Acme"),
        session_id="sess-3",
    )
    assert result.success is True
    assert result.method == "form_fill_submit"


@pytest.mark.asyncio
async def test_apply_to_job_fails_closed_without_task_bound_human_approval() -> None:
    service = JobApplyService(user_id="alice")
    job = Job(url="https://example.org/job/approval", title="ML Engineer", company="Example")

    result = await service.apply_to_job(job, session_id="task-alice-1")

    assert result.success is False
    assert result.method == "approval_required"
    assert "task-scoped HITL approval" in (result.error or "")
    assert job.status.value == "discovered"
