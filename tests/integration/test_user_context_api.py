"""Integration tests for User Context API endpoints."""

import pytest

from aria.core.user_context.schema import ProfileSource, UserProfile


@pytest.fixture(autouse=True)
def _reset_singletons(tmp_path, monkeypatch):
    import aria.core.user_context.manager as m_mod
    import aria.core.user_context.storage as s_mod
    from aria.config import get_settings

    monkeypatch.setattr(get_settings().user_context, "storage_path", str(tmp_path / "context"))
    s_mod._storage = None
    m_mod._managers = {}
    yield
    s_mod._storage = None
    m_mod._managers = {}


class TestGetContext:
    def test_get_context_creates_default(self, owner_client):
        resp = owner_client.get("/api/user-context/integration-user")
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "integration-user"
        assert data["identity"] is not None
        assert data["preferences"] is not None

    def test_get_context_with_prompt(self, owner_client):
        resp = owner_client.get("/api/user-context/integration-user")
        data = resp.json()
        assert "context_for_prompt" in data
        assert data["context_for_prompt"]["preferences"]["language"] == "fa"


class TestProfile:
    def test_update_profile(self, owner_client):
        resp = owner_client.put(
            "/api/user-context/integration-user/profile",
            json={
                "display_name": "Ali Karimi",
                "headline": "Senior SWE",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["updated"] is True

    def test_get_profile_after_update(self, owner_client):
        owner_client.put(
            "/api/user-context/integration-user/profile", json={"display_name": "Test User"}
        )
        resp = owner_client.get("/api/user-context/integration-user")
        assert resp.status_code == 200
        assert resp.json()["profile"] is not None

    def test_patch_profile_alias(self, owner_client):
        resp = owner_client.patch(
            "/api/user-context/integration-user/profile",
            json={
                "display_name": "Patch User",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["updated"] is True

    def test_upload_resume_handles_locked_temp_file(
        self, owner_client, monkeypatch: pytest.MonkeyPatch
    ):
        open_handles = []

        def _fake_from_resume(self, file_path):  # noqa: ANN001
            handle = open(file_path, "rb")  # noqa: SIM115
            open_handles.append(handle)
            return UserProfile(
                profile_id="profile_test_resume",
                user_id="integration-user",
                display_name="Resume User",
                source=ProfileSource.RESUME_PARSE,
            )

        monkeypatch.setattr(
            "aria.core.user_context.profile_builder.ProfileBuilder.from_resume",
            _fake_from_resume,
        )

        resp = owner_client.post(
            "/api/user-context/integration-user/profile/resume",
            files={"file": ("resume.pdf", b"%PDF-1.4 fake", "application/pdf")},
        )
        assert resp.status_code == 200
        assert resp.json()["parsed"] is True

        for handle in open_handles:
            handle.close()


class TestPreferences:
    def test_get_preferences(self, owner_client):
        resp = owner_client.get("/api/user-context/integration-user/preferences")
        assert resp.status_code == 200
        data = resp.json()
        assert "language" in data
        assert data["language"] == "fa"

    def test_update_preferences(self, owner_client):
        resp = owner_client.patch(
            "/api/user-context/integration-user/preferences",
            json={
                "auto_apply_threshold": 85,
                "language": "en",
            },
        )
        assert resp.status_code == 200
        assert "auto_apply_threshold" in resp.json()["updated"]
        assert "language" in resp.json()["updated"]


class TestFeedback:
    def test_submit_feedback(self, owner_client):
        resp = owner_client.post(
            "/api/user-context/integration-user/feedback",
            json={
                "rating": 4,
                "text": "Very helpful!",
                "category": "praise",
                "domain": "job_apply",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["rating"] == 4
        assert resp.json()["feedback_id"].startswith("fb_")


class TestHistory:
    def test_get_empty_history(self, owner_client):
        resp = owner_client.get("/api/user-context/integration-user/history")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0


def test_other_principal_cannot_read_or_modify_owner_context(owner_client, api_principals):
    owner = "/api/user-context/integration-user"
    assert (
        owner_client.put(owner + "/profile", json={"display_name": "Owner fixture"}).status_code
        == 200
    )
    other = {"x-api-key": api_principals["integration-other"]}
    assert owner_client.get(owner, headers=other).status_code == 404
    assert (
        owner_client.patch(
            owner + "/profile", json={"display_name": "Other fixture"}, headers=other
        ).status_code
        == 404
    )
    assert owner_client.get(owner).json()["profile"]["display_name"] == "Owner fixture"
