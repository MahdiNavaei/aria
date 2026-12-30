from __future__ import annotations


def test_phase10_permission_simulator_and_perf_lab_and_health_badge(
    admin_client, monkeypatch
) -> None:
    from aria.api.routes import integrations

    monkeypatch.setattr(integrations, "_INTEGRATION_STATES", {})
    monkeypatch.setenv("ARIA_FLAG_PHASE10_PERMISSION_SIMULATOR_ENABLED", "true")
    monkeypatch.setenv("ARIA_FLAG_PHASE10_PERF_LAB_ENABLED", "true")
    monkeypatch.setenv("ARIA_FLAG_PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED", "true")

    resp = admin_client.post(
        "/api/integrations/mcp/simulate-state",
        json={"state": "limited", "missing_scopes": ["mcp:write"], "granted_scopes": ["mcp:read"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "limited"
    assert "mcp:write" in body["missing_scopes"]

    perf = admin_client.get(
        "/api/dev/perf-lab/run-detail", params={"events": 400, "include_deferred": False}
    )
    assert perf.status_code == 200
    perf_body = perf.json()
    assert perf_body["lazy_sections"]["essential_ready"] is True
    assert "deferred" not in perf_body

    perf_deferred = admin_client.get(
        "/api/dev/perf-lab/run-detail", params={"events": 400, "include_deferred": True}
    )
    assert perf_deferred.status_code == 200
    assert "deferred" in perf_deferred.json()

    badge = admin_client.get("/api/dev/golden-path-health")
    assert badge.status_code == 200
    badge_body = badge.json()
    assert badge_body["status"] in {"green", "degraded"}
    assert "time_to_value_seconds" in badge_body
