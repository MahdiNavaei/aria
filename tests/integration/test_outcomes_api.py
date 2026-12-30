"""Integration tests for Outcomes API endpoints."""

import pytest


@pytest.fixture(autouse=True)
def _reset_tracker_singleton(tmp_path, monkeypatch):
    """Reset tracker singleton to avoid cross-test contamination."""
    import aria.core.outcomes.tracker as mod
    from aria.config import get_settings

    monkeypatch.setattr(get_settings().outcome_tracking, "storage_path", str(tmp_path / "outcomes"))
    mod._tracker = None
    yield
    mod._tracker = None


class TestOutcomesCRUD:
    def test_create_outcome(self, admin_client):
        resp = admin_client.post(
            "/api/outcomes",
            json={
                "application_id": "int_test_app_1",
                "company_name": "TestCorp",
                "job_title": "Software Engineer",
                "platform": "linkedin",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "outcome_id" in data
        assert data["status"] == "applied"

    def test_list_outcomes(self, admin_client):
        # Create one first
        admin_client.post(
            "/api/outcomes", json={"application_id": "int_test_list_1", "company_name": "ListCo"}
        )
        resp = admin_client.get("/api/outcomes")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "outcomes" in data
        assert data["total"] >= 1

    def test_list_by_status(self, admin_client):
        resp = admin_client.get("/api/outcomes?status=applied")
        assert resp.status_code == 200

    def test_get_outcome(self, admin_client):
        create_resp = admin_client.post("/api/outcomes", json={"application_id": "int_test_get_1"})
        oid = create_resp.json()["outcome_id"]
        resp = admin_client.get(f"/api/outcomes/{oid}")
        assert resp.status_code == 200
        assert resp.json()["outcome_id"] == oid

    def test_get_nonexistent(self, admin_client):
        resp = admin_client.get("/api/outcomes/nonexistent_id")
        assert resp.status_code == 404

    def test_update_status(self, admin_client):
        create_resp = admin_client.post(
            "/api/outcomes", json={"application_id": "int_test_update_1"}
        )
        oid = create_resp.json()["outcome_id"]
        resp = admin_client.patch(
            f"/api/outcomes/{oid}/status",
            json={
                "status": "interview_phone",
                "source": "manual",
                "notes": "Phone screen scheduled",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "interview_phone"

    def test_update_feedback(self, admin_client):
        create_resp = admin_client.post("/api/outcomes", json={"application_id": "int_test_fb_1"})
        oid = create_resp.json()["outcome_id"]
        resp = admin_client.patch(
            f"/api/outcomes/{oid}/feedback",
            json={
                "user_notes": "Great company culture",
                "would_apply_again": True,
            },
        )
        assert resp.status_code == 200
        assert resp.json()["feedback_updated"] is True

    def test_delete_outcome(self, admin_client):
        create_resp = admin_client.post("/api/outcomes", json={"application_id": "int_test_del_1"})
        oid = create_resp.json()["outcome_id"]
        resp = admin_client.delete(f"/api/outcomes/{oid}")
        assert resp.status_code == 200
        assert resp.json()["deleted"] is True
        # Verify it's gone
        resp2 = admin_client.get(f"/api/outcomes/{oid}")
        assert resp2.status_code == 404


class TestOutcomeStats:
    def test_stats(self, admin_client):
        resp = admin_client.get("/api/outcomes/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "by_status" in data
        assert "success_rate" in data


class TestOutcomeReports:
    def test_weekly_report(self, admin_client):
        resp = admin_client.get("/api/outcomes/report/weekly?format=json")
        assert resp.status_code == 200
        data = resp.json()
        assert data["report_type"] == "weekly"
        assert "funnel" in data

    def test_monthly_report(self, admin_client):
        resp = admin_client.get("/api/outcomes/report/monthly?format=json")
        assert resp.status_code == 200
        data = resp.json()
        assert data["report_type"] == "monthly"


class TestOutcomeFunnel:
    def test_funnel(self, admin_client):
        resp = admin_client.get("/api/outcomes/funnel")
        assert resp.status_code == 200
        data = resp.json()
        assert "response_rate" in data
        assert "interview_rate" in data


class TestAnalyticsBIEndpoints:
    def test_funnel_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/funnel")
        assert resp.status_code == 200

    def test_roi_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/roi")
        assert resp.status_code == 200

    def test_trends_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/trends")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_insights_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/insights")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_platform_roi_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/platform-roi")
        assert resp.status_code == 200

    def test_dashboard_endpoint(self, admin_client):
        resp = admin_client.get("/api/analytics/dashboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "funnel" in data or "error" in data
