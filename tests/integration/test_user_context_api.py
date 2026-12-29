"""Integration tests for User Context API endpoints."""

import pytest
from fastapi.testclient import TestClient

from aria.api.main import app
from aria.core.user_context.schema import ProfileSource, UserProfile

client = TestClient(app)


@pytest.fixture(autouse=True)
def _reset_singletons():
    import aria.core.user_context.storage as s_mod
    import aria.core.user_context.manager as m_mod
    s_mod._storage = None
    m_mod._managers = {}
    yield
    s_mod._storage = None
    m_mod._managers = {}


class TestGetContext:
    def test_get_context_creates_default(self):
        resp = client.get("/api/user-context/test_api_user")
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "test_api_user"
        assert data["identity"] is not None
        assert data["preferences"] is not None

    def test_get_context_with_prompt(self):
        resp = client.get("/api/user-context/test_api_user2")
        data = resp.json()
        assert "context_for_prompt" in data
        assert data["context_for_prompt"]["preferences"]["language"] == "fa"


class TestProfile:
    def test_update_profile(self):
        resp = client.put("/api/user-context/test_profile_user/profile", json={
            "display_name": "Ali Karimi",
            "headline": "Senior SWE",
        })
        assert resp.status_code == 200
        assert resp.json()["updated"] is True

    def test_get_profile_after_update(self):
        client.put("/api/user-context/test_profile_get/profile", json={"display_name": "Test User"})
        resp = client.get("/api/user-context/test_profile_get")
        assert resp.status_code == 200
        assert resp.json()["profile"] is not None

    def test_patch_profile_alias(self):
        resp = client.patch("/api/user-context/test_profile_patch/profile", json={
            "display_name": "Patch User",
        })
        assert resp.status_code == 200
        assert resp.json()["updated"] is True

    def test_upload_resume_handles_locked_temp_file(self, monkeypatch: pytest.MonkeyPatch):
        open_handles = []

        def _fake_from_resume(self, file_path):  # noqa: ANN001
            handle = open(file_path, "rb")  # noqa: SIM115
            open_handles.append(handle)
            return UserProfile(
                profile_id="profile_test_resume",
                user_id="test_resume_user",
                display_name="Resume User",
                source=ProfileSource.RESUME_PARSE,
            )

        monkeypatch.setattr(
            "aria.core.user_context.profile_builder.ProfileBuilder.from_resume",
            _fake_from_resume,
        )

        resp = client.post(
            "/api/user-context/test_resume_user/profile/resume",
            files={"file": ("resume.pdf", b"%PDF-1.4 fake", "application/pdf")},
        )
        assert resp.status_code == 200
        assert resp.json()["parsed"] is True

        for handle in open_handles:
            handle.close()


class TestPreferences:
    def test_get_preferences(self):
        resp = client.get("/api/user-context/test_pref_user/preferences")
        assert resp.status_code == 200
        data = resp.json()
        assert "language" in data
        assert data["language"] == "fa"

    def test_update_preferences(self):
        resp = client.patch("/api/user-context/test_pref_user2/preferences", json={
            "auto_apply_threshold": 85,
            "language": "en",
        })
        assert resp.status_code == 200
        assert "auto_apply_threshold" in resp.json()["updated"]
        assert "language" in resp.json()["updated"]


class TestFeedback:
    def test_submit_feedback(self):
        resp = client.post("/api/user-context/test_fb_user/feedback", json={
            "rating": 4,
            "text": "Very helpful!",
            "category": "praise",
            "domain": "job_apply",
        })
        assert resp.status_code == 200
        assert resp.json()["rating"] == 4
        assert resp.json()["feedback_id"].startswith("fb_")


class TestHistory:
    def test_get_empty_history(self):
        resp = client.get("/api/user-context/test_hist_user/history")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0
