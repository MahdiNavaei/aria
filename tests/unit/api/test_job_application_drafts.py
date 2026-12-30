from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from starlette.requests import Request

import aria.api.routes.jobs as jobs_routes
import aria.api.routes.tasks as tasks_routes
import aria.core.brain.nodes.hitl as hitl_module
from aria.api.routes.jobs import ApplicationDraftDecisionRequest
from aria.api.routes.tasks import HITLResponse


class _DraftStore:
    def __init__(self) -> None:
        self.sessions: dict[str, dict] = {}
        self.pending: set[str] = set()
        self.locks: set[str] = set()

    async def acquire_lock(self, name: str, ttl: int = 15) -> bool:  # noqa: ARG002
        if name in self.locks:
            return False
        self.locks.add(name)
        return True

    async def release_lock(self, name: str) -> None:
        self.locks.discard(name)

    async def get_session_state(self, key: str) -> dict | None:
        return self.sessions.get(key)

    async def set_session_state(self, key: str, value: dict) -> None:
        self.sessions[key] = dict(value)

    async def hitl_pending_add(self, session_id: str, expires_at: float | None = None) -> None:
        self.pending.add(session_id)

    async def hitl_pending_remove(self, session_id: str) -> None:
        self.pending.discard(session_id)

    async def hitl_expire_if_pending(
        self,
        session_id: str,
        now_ts: float,
        *,
        transition_id: str | None = None,  # noqa: ARG002
        expected_request_id: str | None = None,
    ) -> dict:
        state = self.sessions.get(f"hitl:{session_id}") or {}
        if expected_request_id and (state.get("request") or {}).get("request_id") != expected_request_id:
            return {"changed": False}
        if state.get("status") != "pending" or float(state.get("expires_at") or 0) > now_ts:
            return {"changed": False}
        state["status"] = "expired"
        state["decision_state"] = "expired"
        self.sessions[f"hitl:{session_id}"] = state
        self.pending.discard(session_id)
        return {"changed": True}

    async def hitl_respond_if_waiting(
        self,
        session_id: str,
        request_id: str | None,
        response: dict,
        responded_at: str,
        *,
        transition_id: str | None = None,  # noqa: ARG002
        fencing_token: int | None = None,  # noqa: ARG002
    ) -> dict:
        state = self.sessions.get(f"hitl:{session_id}") or {}
        request = state.get("request") or {}
        if state.get("status") != "pending":
            return {"changed": False, "reason": "already_resolved"}
        if float(state.get("expires_at") or 0) <= datetime.now(UTC).timestamp():
            state["status"] = "expired"
            state["decision_state"] = "expired"
            self.sessions[f"hitl:{session_id}"] = state
            self.pending.discard(session_id)
            return {"changed": False, "reason": "expired"}
        if str(request.get("request_id") or "") != str(request_id or ""):
            return {"changed": False, "reason": "request_id_mismatch"}
        state["status"] = "responded"
        state["decision_state"] = "approved" if response.get("action") == "approve" else "rejected"
        state["response"] = dict(response)
        state["responded_at"] = responded_at
        self.sessions[f"hitl:{session_id}"] = state
        self.pending.discard(session_id)
        return {"changed": True}


def _request(user_id: str) -> Request:
    request = Request(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/jobs",
            "raw_path": b"/api/jobs",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 1234),
            "server": ("127.0.0.1", 8000),
            "path_params": {},
        },
    )
    request.state.principal = SimpleNamespace(user_id=user_id)
    return request


def _sample_profile() -> SimpleNamespace:
    return SimpleNamespace(
        display_name="Example Candidate",
        email="candidate@example.test",
        phone=None,
        location=SimpleNamespace(city="Helsinki", region=None, country="FI"),
        headline="Engineer",
        summary="Synthetic test profile",
        skills=[SimpleNamespace(name="Python")],
        experience=[],
        education=[],
        linkedin_url=None,
        github_url=None,
        portfolio_url=None,
        resume_file_path=None,
    )


@pytest.mark.asyncio
async def test_application_draft_is_owner_bound_durable_and_one_time(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _DraftStore()
    job = jobs_routes.Job(job_id="job-1", url="https://jobs.example.test/1", title="Engineer", company="Example")
    monkeypatch.setattr(jobs_routes, "_load_job", lambda job_id, user_id: job if job_id == job.job_id else None)
    async def _profile(_user_id: str):
        return _sample_profile()
    async def _store():
        return store
    monkeypatch.setattr(jobs_routes, "_load_core_profile", _profile)
    monkeypatch.setattr(jobs_routes, "get_state_store", _store)
    monkeypatch.setattr(hitl_module, "get_state_store", _store)
    monkeypatch.setattr(tasks_routes, "_safe_state_store", _store)

    first = await jobs_routes.prepare_application_draft(job.job_id, _request("alice"))
    retry = await jobs_routes.prepare_application_draft(job.job_id, _request("alice"))
    assert first["task_id"] == retry["task_id"]
    assert first["status"] == "pending"
    assert first["submitted"] is False

    bob = _request("bob")
    with pytest.raises(HTTPException) as denied:
        await jobs_routes.decide_application_draft(
            job.job_id,
            first["task_id"],
            ApplicationDraftDecisionRequest(
                request_id=first["request_id"],
                fingerprint=first["fingerprint"],
                action="approve",
            ),
            bob,
        )
    assert denied.value.status_code == 404

    with pytest.raises(HTTPException) as wrong_id:
        await jobs_routes.decide_application_draft(
            job.job_id,
            first["task_id"],
            ApplicationDraftDecisionRequest(
                request_id="wrong-request",
                fingerprint=first["fingerprint"],
                action="approve",
            ),
            _request("alice"),
        )
    assert wrong_id.value.status_code == 409

    with pytest.raises(HTTPException) as wrong_fingerprint:
        await jobs_routes.decide_application_draft(
            job.job_id,
            first["task_id"],
            ApplicationDraftDecisionRequest(
                request_id=first["request_id"],
                fingerprint="0" * 64,
                action="approve",
            ),
            _request("alice"),
        )
    assert wrong_fingerprint.value.status_code == 409

    with pytest.raises(HTTPException) as generic_bypass:
        await tasks_routes.submit_hitl(
            first["task_id"],
            HITLResponse(action="approve", request_id=first["request_id"]),
            _request("alice"),
        )
    assert generic_bypass.value.status_code == 409
    assert store.sessions[f"hitl:{first['task_id']}"]["status"] == "pending"
    approved = await jobs_routes.decide_application_draft(
        job.job_id,
        first["task_id"],
        ApplicationDraftDecisionRequest(
            request_id=first["request_id"],
            fingerprint=first["fingerprint"],
            action="approve",
        ),
        _request("alice"),
    )
    assert approved["status"] == "approved_preview"
    assert approved["submitted"] is False

    with pytest.raises(HTTPException) as replay:
        await jobs_routes.decide_application_draft(
            job.job_id,
            first["task_id"],
            ApplicationDraftDecisionRequest(
                request_id=first["request_id"],
                fingerprint=first["fingerprint"],
                action="approve",
            ),
            _request("alice"),
        )
    assert replay.value.status_code == 409


@pytest.mark.asyncio
async def test_application_draft_expires_and_recovers_after_store_recreation(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _DraftStore()
    job = jobs_routes.Job(job_id="job-2", url="https://jobs.example.test/2", title="Engineer", company="Example")
    monkeypatch.setattr(jobs_routes, "_load_job", lambda job_id, user_id: job if job_id == job.job_id else None)
    async def _profile(_user_id: str):
        return _sample_profile()
    async def _store():
        return store
    monkeypatch.setattr(jobs_routes, "_load_core_profile", _profile)
    monkeypatch.setattr(jobs_routes, "get_state_store", _store)
    monkeypatch.setattr(hitl_module, "get_state_store", _store)

    prepared = await jobs_routes.prepare_application_draft(job.job_id, _request("alice"))
    store.sessions[f"hitl:{prepared['task_id']}"]["expires_at"] = datetime.now(UTC).timestamp() - 1
    with pytest.raises(HTTPException) as expired:
        await jobs_routes.decide_application_draft(
            job.job_id,
            prepared["task_id"],
            ApplicationDraftDecisionRequest(
                request_id=prepared["request_id"],
                fingerprint=prepared["fingerprint"],
                action="approve",
            ),
            _request("alice"),
        )
    assert expired.value.status_code == 409
    persisted = await jobs_routes.get_application_draft(job.job_id, _request("alice"))
    assert persisted["status"] == "expired"

    recreated = _DraftStore()
    recreated.sessions = {key: dict(value) for key, value in store.sessions.items()}
    recreated.pending = set(store.pending)
    async def _restarted_store():
        return recreated
    monkeypatch.setattr(jobs_routes, "get_state_store", _restarted_store)
    recovered = await jobs_routes.get_application_draft(job.job_id, _request("alice"))
    assert recovered["task_id"] == prepared["task_id"]
    assert recovered["status"] == "expired"


@pytest.mark.asyncio
async def test_superseded_application_draft_cannot_be_approved(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _DraftStore()
    job = jobs_routes.Job(job_id="job-3", url="https://jobs.example.test/3", title="Engineer", company="Example")
    profile = _sample_profile()
    monkeypatch.setattr(jobs_routes, "_load_job", lambda job_id, user_id: job if job_id == job.job_id else None)

    async def _profile(_user_id: str):
        return profile

    async def _store():
        return store

    monkeypatch.setattr(jobs_routes, "_load_core_profile", _profile)
    monkeypatch.setattr(jobs_routes, "get_state_store", _store)
    monkeypatch.setattr(hitl_module, "get_state_store", _store)

    prior = await jobs_routes.prepare_application_draft(job.job_id, _request("alice"))
    profile.headline = "Updated engineer"
    current = await jobs_routes.prepare_application_draft(job.job_id, _request("alice"))
    assert prior["task_id"] != current["task_id"]
    assert store.sessions[f"hitl:{prior['task_id']}"]["status"] == "expired"

    with pytest.raises(HTTPException) as superseded:
        await jobs_routes.decide_application_draft(
            job.job_id,
            prior["task_id"],
            ApplicationDraftDecisionRequest(
                request_id=prior["request_id"],
                fingerprint=prior["fingerprint"],
                action="approve",
            ),
            _request("alice"),
        )
    assert superseded.value.status_code == 409
    assert store.sessions[f"hitl:{current['task_id']}"]["status"] == "pending"
    recovered = await jobs_routes.get_application_draft(job.job_id, _request("alice"))
    assert recovered["task_id"] == current["task_id"]
    assert recovered["status"] == "pending"


def test_application_preview_uses_core_education_schema_without_inventing_profile_facts() -> None:
    plugin_profile = jobs_routes.PluginUserProfile(
        full_name="Example Candidate",
        email="candidate@example.test",
        location="Tehran, Iran",
        education=[
            {
                "degree": "MSc",
                "field": "Computer Science",
                "institution": "Example University",
                "graduation_year": 2019,
                "gpa": 3.8,
            },
        ],
    )
    core = jobs_routes._plugin_profile_to_core(plugin_profile, "alice")
    preview = jobs_routes._application_profile_preview(core)
    assert core.location is not None
    assert core.location.city == "Tehran, Iran"
    assert core.location.country == ""
    assert core.job_preferences is not None
    assert core.job_preferences.needs_sponsorship is None
    assert preview["education"] == [{
        "degree": "MSc",
        "field_of_study": "Computer Science",
        "institution": "Example University",
        "start_date": None,
        "end_date": "2019",
        "gpa": 3.8,
    }]