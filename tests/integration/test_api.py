import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from aria.config import get_settings
from aria.core.mcp.client import MCPToolError
from aria.core.policy_wall.models import PolicyDecision, PolicyEvaluation
from aria.core.policy_wall.reason_codes import PolicyReasonCode


def test_health(owner_client) -> None:
    response = owner_client.get("/health/")
    assert response.status_code == 200
    assert response.json().get("status") == "ok"



def test_authenticated_admin_role_is_server_derived(owner_client, admin_client) -> None:
    member = owner_client.get("/api/auth/me")
    administrator = admin_client.get("/api/auth/me")
    assert member.status_code == administrator.status_code == 200
    assert member.json() == {"user_id": "integration-user", "is_admin": False}
    assert administrator.json() == {"user_id": "integration-admin", "is_admin": True}
    assert owner_client.get("/api/metrics/").status_code == 403
    assert admin_client.get("/api/metrics/").status_code == 200


def test_warmup_status_schema(admin_client) -> None:
    """GET /api/warmup/status returns expected schema."""
    response = admin_client.get("/api/warmup/status")
    assert response.status_code == 200
    body = response.json()
    assert "state" in body
    assert "last_run_ts" in body
    assert "checks" in body
    assert "failures" in body
    assert body["state"] in ("idle", "running", "completed", "completed_with_failures")


def test_warmup_run_returns_run_id(admin_client) -> None:
    """POST /api/warmup/run returns run_id immediately."""
    response = admin_client.post("/api/warmup/run")
    assert response.status_code == 200
    body = response.json()
    assert "run_id" in body
    assert body["state"] == "running"


def test_create_task(owner_client) -> None:
    response = owner_client.post(
        "/api/tasks/",
        json={"goal": "Test task", "domain": "job_apply", "auto_execute": False},
    )
    assert response.status_code == 200
    body = response.json()
    assert "task_id" in body
    assert body["status"] in {"created", "running"}


def test_create_task_auto_domain_routes_to_desktop(owner_client) -> None:
    response = owner_client.post(
        "/api/tasks/",
        json={
            "goal": "Open Excel and click the first cell",
            "domain": "auto",
            "auto_execute": False,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["domain"] == "desktop"


def test_task_lifecycle_works_with_fallback_store(
    owner_client, monkeypatch, api_principals
) -> None:
    # The real InMemoryStateStore is installed by the fixture and is the same
    # authority used for creation and subsequent owner checks.
    created = owner_client.post(
        "/api/tasks/",
        json={"goal": "Fallback task", "domain": "job_apply", "auto_execute": False},
    )
    assert created.status_code == 200
    task_id = created.json()["task_id"]
    fetched = owner_client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "created"
    assert fetched.json()["goal"] == "Fallback task"
    other_headers = {"x-api-key": api_principals["integration-other"]}
    assert owner_client.get(f"/api/tasks/{task_id}", headers=other_headers).status_code == 404
    history = owner_client.get("/api/tasks/").json()["tasks"]
    assert any(item["task_id"] == task_id and item["goal"] == "Fallback task" for item in history)


def test_create_task_fails_closed_when_authoritative_store_unavailable(
    owner_client, monkeypatch
) -> None:
    from aria.api.routes import tasks as tasks_module

    async def unavailable():
        raise ConnectionError("synthetic disconnected store")

    def unexpected_start(*args, **kwargs):
        raise AssertionError("an unowned task must never start")

    monkeypatch.setattr(tasks_module, "get_state_store", unavailable)
    monkeypatch.setattr(tasks_module, "_spawn_background_task", unexpected_start)
    result = owner_client.post(
        "/api/tasks/",
        json={"goal": "Do not start this task", "domain": "job_apply", "auto_execute": True},
    )
    assert result.status_code == 503
    assert result.json()["detail"] == "task_ownership_store_unavailable"


def test_extract_job(owner_client) -> None:
    response = owner_client.post(
        "/api/jobs/extract",
        json={"url": "https://example.com/job"},
    )
    assert response.status_code in {200, 400}


def test_metrics_health_includes_adaptive_and_qlora_state(admin_client) -> None:
    response = admin_client.get("/api/metrics/health")
    assert response.status_code == 200
    payload = response.json()
    assert "mcp" in payload
    assert "mcp_details" in payload
    assert "llm_adaptive_routing" in payload
    assert "qlora_background_worker" in payload
    assert "qlora_pending_runs" in payload
    assert "qlora_running_runs" in payload


def test_metrics_web_vitals_endpoint(admin_client) -> None:
    response = admin_client.post(
        "/api/metrics/web-vitals",
        json={
            "name": "LCP",
            "value": 1234.5,
            "label": "good",
            "id": "vital-1",
            "url": "/",
            "timestamp": 1739160000,
        },
    )
    assert response.status_code == 200
    assert response.json().get("status") == "ok"


def test_analytics_frontend_contract_fields(admin_client) -> None:
    response = admin_client.get("/api/analytics/?period=week")
    assert response.status_code == 200
    payload = response.json()
    assert "applications" in payload
    assert "success_rate" in payload
    assert "applications_chart" in payload


def test_metrics_handles_none_values_in_yesterday_cache(
    admin_client, monkeypatch, tmp_path
) -> None:  # noqa: ANN001
    from aria.api.routes import metrics as metrics_module

    jobs_dir = tmp_path / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    (jobs_dir / "job-1.json").write_text(
        json.dumps({"status": "applied", "hitl_required": False}, ensure_ascii=False),
        encoding="utf-8",
    )

    async def _fake_safe_state_store():  # noqa: ANN202
        return object()

    async def _fake_store_cache_get(_store, key: str):  # noqa: ANN001
        if key == "metrics:dashboard":
            return None
        if key == "metrics:yesterday":
            return {
                "tasks_today": None,
                "success_rate": None,
                "hitl_rate": None,
                "jobs_applied": None,
            }
        return None

    monkeypatch.setattr(metrics_module, "_safe_state_store", _fake_safe_state_store)
    monkeypatch.setattr(metrics_module, "_store_cache_get", _fake_store_cache_get)
    monkeypatch.setattr(
        metrics_module,
        "get_settings",
        lambda: SimpleNamespace(job_apply=SimpleNamespace(jobs_dir=str(jobs_dir))),
    )

    response = admin_client.get("/api/metrics/")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["tasks_delta"], int)
    assert isinstance(payload["jobs_delta"], int)
    assert isinstance(payload["success_delta"], float)
    assert isinstance(payload["hitl_delta"], float)


def test_metrics_uses_task_history_as_dashboard_authority(
    admin_client, monkeypatch, tmp_path
) -> None:  # noqa: ANN001
    from aria.api.routes import metrics as metrics_module

    now = datetime.now(UTC).isoformat()
    yesterday = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    task_history = [
        {
            "task_id": "phase70-a",
            "goal": "Read Python downloads",
            "domain": "Generic",
            "status": "completed",
            "created_at": now,
            "updated_at": now,
            "hitl_response": "approve",
        },
        {
            "task_id": "phase70-b",
            "goal": "Read Python downloads again",
            "domain": "Generic",
            "status": "running",
            "created_at": now,
            "updated_at": now,
        },
        {
            "task_id": "phase70-old",
            "goal": "Previous day",
            "domain": "Generic",
            "status": "completed",
            "created_at": yesterday,
            "updated_at": yesterday,
        },
    ]

    async def _fake_safe_state_store():  # noqa: ANN202
        return object()

    async def _fake_store_cache_get(_store, _key: str):  # noqa: ANN001
        return None

    async def _fake_read_task_history_state(_store):  # noqa: ANN001, ANN202
        return task_history

    monkeypatch.setattr(metrics_module, "_safe_state_store", _fake_safe_state_store)
    monkeypatch.setattr(metrics_module, "_store_cache_get", _fake_store_cache_get)
    monkeypatch.setattr(metrics_module, "read_task_history_state", _fake_read_task_history_state)
    monkeypatch.setattr(
        metrics_module,
        "get_settings",
        lambda: SimpleNamespace(job_apply=SimpleNamespace(jobs_dir=str(tmp_path / "jobs"))),
    )

    response = admin_client.get("/api/metrics/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["tasks_today"] == 2
    assert payload["success_rate"] == 66.7
    assert payload["hitl_rate"] == 33.3
    assert payload["jobs_applied"] == 0


def test_recent_tasks_falls_back_to_task_history(admin_client, monkeypatch) -> None:  # noqa: ANN001
    from aria.api.routes import metrics as metrics_module

    now = datetime.now(UTC).isoformat()

    async def _fake_safe_state_store():  # noqa: ANN202
        return object()

    async def _fake_store_cache_get(_store, _key: str):  # noqa: ANN001
        return None

    async def _fake_read_task_history_state(_store):  # noqa: ANN001, ANN202
        return [
            {
                "task_id": "phase70-history",
                "goal": "Read Python downloads",
                "domain": "Generic",
                "status": "completed",
                "created_at": now,
                "updated_at": now,
                "last_response": "Structured result persisted.",
                "evidence_bundle_ref": {"manifest_path": "manifest.json"},
            },
        ]

    monkeypatch.setattr(metrics_module, "_safe_state_store", _fake_safe_state_store)
    monkeypatch.setattr(metrics_module, "_store_cache_get", _fake_store_cache_get)
    monkeypatch.setattr(metrics_module, "read_task_history_state", _fake_read_task_history_state)

    response = admin_client.get("/api/metrics/recent-tasks?limit=1")
    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["id"] == "phase70-history"
    assert payload[0]["domain"] == "Generic"
    assert payload[0]["evidence_bundle_ref"]["manifest_path"] == "manifest.json"


def test_failures_analysis_frontend_contract_fields(admin_client) -> None:
    response = admin_client.get("/api/failures/analysis?hours=24")
    assert response.status_code == 200
    payload = response.json()
    assert "top_clusters" in payload
    assert "recent_failures" in payload
    assert isinstance(payload["top_clusters"], list)
    assert isinstance(payload["recent_failures"], list)


def test_inspector_trace_frontend_contract_fields(admin_client) -> None:
    response = admin_client.get("/api/why-not/trace/test-trace")
    assert response.status_code == 200
    payload = response.json()
    assert "explanations" in payload
    assert isinstance(payload["explanations"], list)


def test_artifact_promote_and_rollback_endpoints(admin_client, tmp_path, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings.learning, "artifacts_dir", str(tmp_path / "artifacts"))
    skill_path = Path(settings.learning.artifacts_dir) / "skills" / "__test_artifact__.json"
    skill_path.parent.mkdir(parents=True, exist_ok=True)
    skill_path.write_text(
        json.dumps({"name": "Test Skill", "confidence": 0.2}, ensure_ascii=False),
        encoding="utf-8",
    )
    try:
        promote = admin_client.post("/api/artifacts/__test_artifact__/promote")
        assert promote.status_code == 200
        promoted_payload = json.loads(skill_path.read_text(encoding="utf-8"))
        assert promoted_payload.get("lifecycle_status") == "promoted"
        assert float(promoted_payload.get("confidence", 0.0)) >= 0.8

        rollback = admin_client.post("/api/artifacts/__test_artifact__/rollback")
        assert rollback.status_code == 200
        rolled_payload = json.loads(skill_path.read_text(encoding="utf-8"))
        assert rolled_payload.get("lifecycle_status") == "rolled_back"
        assert float(rolled_payload.get("confidence", 1.0)) <= 0.5
    finally:
        if skill_path.exists():
            skill_path.unlink()


def test_stt_transcribe_endpoint(owner_client, monkeypatch) -> None:  # noqa: ANN001
    def _fake_transcribe(self, _path):  # noqa: ANN001
        return "سلام دنیا"

    monkeypatch.setattr("aria.core.voice.stt.FastPersianSTT.transcribe", _fake_transcribe)

    response = owner_client.post(
        "/api/stt/transcribe?language=fa&engine=fast",
        files={"file": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["text"] == "سلام دنیا"
    assert payload["language"] == "fa"


def test_mcp_status_and_connect_routes(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _FakeMCP:
        def __init__(self) -> None:
            self.sessions = {"cursor": object()}
            self._tools = ["cursor.editor.open_file"]

        async def connect(self, server_name, command=None, endpoint=None):  # noqa: ANN001
            _ = command, endpoint
            name = str(server_name)
            self.sessions[name] = object()
            self._tools.append(f"{name}.tool")
            return True

        async def disconnect(self, server_name):  # noqa: ANN001
            self.sessions.pop(server_name, None)
            self._tools = [t for t in self._tools if not t.startswith(f"{server_name}.")]

        def get_available_tools(self):
            return list(self._tools)

        def get_tool_schema(self, _tool_name):  # noqa: ANN001
            return {"type": "object"}

        def get_health_snapshot(self):
            return {
                "status": "connected" if self.sessions else "disconnected",
                "last_check_timestamp": "2026-02-18T00:00:00+00:00",
                "last_error_code": None,
                "last_error_message": None,
                "endpoint": "stdio://node tools/cursor-mcp-server.js",
                "resolved_endpoint": "stdio://node tools/cursor-mcp-server.js",
                "configured_endpoint": "stdio://cursor-mcp-server",
                "retry_hint": "Start MCP server and retry.",
                "start_command_hint": "node tools/cursor-mcp-server.js",
                "transport": "stdio",
                "last_mcp_tool_failure": None,
            }

    fake = _FakeMCP()
    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: fake)

    status = admin_client.get("/api/mcp/status")
    assert status.status_code == 200
    assert status.json()["schema_version"].startswith("mcp.api.")
    assert status.json()["connection_state"] in {"connected", "disconnected", "degraded", "blocked"}
    assert "connected_servers" in status.json()
    assert "diagnostics" in status.json()
    diagnostics = status.json()["diagnostics"]
    assert "endpoint" in diagnostics
    assert "resolved_endpoint" in diagnostics
    assert "configured_endpoint" in diagnostics
    assert "transport" in diagnostics
    assert "start_command_hint" in diagnostics
    assert "last_mcp_tool_failure" in diagnostics

    connect = admin_client.post("/api/mcp/connect", json={"server_name": "cursor"})
    assert connect.status_code == 200
    assert connect.json()["connected"] is True
    blocked = admin_client.post(
        "/api/mcp/connect",
        json={"server_name": "cursor", "command": ["node", "unregistered-fixture.js"]},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["code"] == "mcp_command_override_not_authorized"


def test_mcp_connect_failure_returns_typed_diagnostic(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _FailMCP:
        sessions = {}

        async def connect(self, _server_name, command=None, endpoint=None):  # noqa: ANN001
            _ = command, endpoint
            return False

        def get_available_tools(self):
            return []

        def get_health_snapshot(self):
            return {
                "status": "disconnected",
                "last_check_timestamp": "2026-02-18T00:00:00+00:00",
                "last_error_code": "MCP_PORT_CLOSED",
                "last_error_message": "No MCP server is running.",
                "endpoint": "stdio://node tools/cursor-mcp-server.js",
                "resolved_endpoint": "stdio://node tools/cursor-mcp-server.js",
                "configured_endpoint": "stdio://cursor-mcp-server",
                "retry_hint": "Start MCP server and retry.",
                "start_command_hint": "node tools/cursor-mcp-server.js",
                "transport": "stdio",
                "last_mcp_tool_failure": None,
            }

    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: _FailMCP())
    response = admin_client.post("/api/mcp/connect", json={"server_name": "cursor"})
    assert response.status_code == 400
    payload = response.json()["detail"]
    assert payload["code"] == "MCP_PORT_CLOSED"
    assert "retry" in payload["retry_hint"].lower()


def test_mcp_call_timeout_returns_deterministic_error_code(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _ToolFailMCP:
        sessions = {"cursor": object()}

        async def call_tool(self, *_args, **_kwargs):  # noqa: ANN002, ANN003
            raise MCPToolError(
                code="MCP_TOOL_TIMEOUT",
                message="timeout",
                tool_name="cursor.playwright_navigate",
                phase="invoke",
                timeout_ms=20000,
                elapsed_ms=20001,
                hint="retry",
            )

    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: _ToolFailMCP())
    response = admin_client.post(
        "/api/mcp/call",
        json={"tool_name": "cursor.playwright_navigate", "arguments": {"url": "about:blank"}},
    )
    assert response.status_code == 504
    payload = response.json()["detail"]
    assert payload["code"] == "MCP_TOOL_TIMEOUT"
    assert payload["tool_name"] == "cursor.playwright_navigate"


def test_mcp_status_normalizes_legacy_diagnostics(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _LegacyMCP:
        sessions = {}

        def get_available_tools(self):
            return []

        def get_health_snapshot(self):
            return {
                "status": "disconnected",
                "last_check_timestamp": "2026-02-18T00:00:00+00:00",
                "last_error_code": "MCP_PORT_CLOSED",
                "last_error_message": "No MCP server is running.",
                "endpoint": "stdio://node",
                "retry_hint": "Start MCP server and retry.",
                "start_command_hint": "node cursor-mcp-server.js",
            }

    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: _LegacyMCP())
    response = admin_client.get("/api/mcp/status")
    assert response.status_code == 200
    diagnostics = response.json()["diagnostics"]
    assert response.json()["schema_version"].startswith("mcp.api.")
    assert response.json()["connection_state"] in {
        "connected",
        "disconnected",
        "degraded",
        "blocked",
    }
    assert diagnostics["configured_endpoint"]
    assert diagnostics["resolved_endpoint"].startswith("stdio://")
    assert diagnostics["endpoint"] == diagnostics["resolved_endpoint"]
    assert diagnostics["transport"] in {"stdio", "http"}
    assert diagnostics["start_command_hint"] == "node tools/cursor-mcp-server.js"
    assert "last_mcp_tool_failure" in diagnostics


def test_mcp_catalog_lists_known_and_discovered_servers(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _CatalogMCP:
        sessions = {"cursor": object(), "memory": object()}

    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: _CatalogMCP())
    monkeypatch.setattr(
        "aria.api.routes.mcp.get_settings",
        lambda: SimpleNamespace(
            policy_wall=SimpleNamespace(
                allowlist=SimpleNamespace(mcp_servers=["cursor", "playwright"])
            ),
            tooling_execution=SimpleNamespace(
                sandbox=SimpleNamespace(
                    mcp_authorized_endpoints=["cursor", "playwright", "memory"]
                ),
            ),
        ),
    )

    response = admin_client.get("/api/mcp/catalog")
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"].startswith("mcp.api.")
    assert payload["custom_server_supported"] is False
    assert payload["allowlisted_servers"] == ["cursor", "playwright"]
    assert payload["authorized_servers"] == ["cursor", "memory", "playwright"]

    servers = {item["server_name"]: item for item in payload["servers"]}
    assert "cursor" in servers
    assert servers["cursor"]["connected"] is True
    assert servers["cursor"]["allowlisted"] is True
    assert "filesystem" in servers
    assert servers["filesystem"]["source"] in {"managed", "config", "default"}
    assert "reliability" in servers["filesystem"]
    assert "latency_ms" in servers["filesystem"]
    assert "risk" in servers["filesystem"]
    assert "cost" in servers["filesystem"]
    assert "memory" in servers
    assert servers["memory"]["connected"] is True
    assert servers["memory"]["requires_explicit_approval"] is True


def test_mcp_connect_unknown_server_rejects_caller_override(admin_client, monkeypatch) -> None:  # noqa: ANN001
    class _PolicyWallAskUser:
        @staticmethod
        def evaluate_input(_request):  # noqa: ANN001
            return PolicyEvaluation(
                decision=PolicyDecision.ASK_USER,
                reason_code=PolicyReasonCode.INPUT_UNKNOWN_MCP,
                remediation_hint="Unknown MCP server requested. Require explicit user consent.",
                evidence_refs=["mcp:custom-mcp"],
                details={"requested_mcp_server": "custom-mcp"},
            )

    class _ConnectMCP:
        sessions = {}

        def __init__(self) -> None:
            self.connected: list[str] = []

        async def connect(self, server_name, command=None, endpoint=None):  # noqa: ANN001
            _ = command, endpoint
            name = str(server_name)
            self.connected.append(name)
            self.sessions[name] = object()
            return True

        def get_available_tools(self):
            return []

    fake_client = _ConnectMCP()
    monkeypatch.setattr("aria.api.routes.mcp.get_mcp_client", lambda: fake_client)
    monkeypatch.setattr("aria.api.routes.mcp.get_policy_wall_engine", lambda: _PolicyWallAskUser())

    blocked = admin_client.post(
        "/api/mcp/connect",
        json={"server_name": "custom-mcp", "command": ["node", "custom-server.js"]},
    )
    assert blocked.status_code == 403
    blocked_detail = blocked.json()["detail"]
    assert blocked_detail["code"] == PolicyReasonCode.INPUT_UNKNOWN_MCP

    allowed = admin_client.post(
        "/api/mcp/connect",
        json={
            "server_name": "custom-mcp",
            "command": ["node", "custom-server.js"],
            "allow_unknown_server": True,
        },
    )
    assert allowed.status_code == 422
    assert fake_client.connected == []
