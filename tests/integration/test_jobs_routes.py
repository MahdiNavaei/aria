from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import aria.api.routes.jobs as jobs_module
from aria.api.main import app
from aria.core.user_context.schema import Skill, UserProfile
from aria.plugins.job_apply.models.job import Job

client = TestClient(app)


def test_list_jobs_returns_normalized_payload(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(jobs_module, "_jobs_dir", lambda: tmp_path)

    job = Job(
        url="https://example.org/job",
        title="Backend Engineer",
        company="Acme",
        location="Remote",
        raw_data={"phase28_match": {"label": "good", "decision": "apply"}},
    )
    (tmp_path / f"{job.job_id}.json").write_text(job.model_dump_json(indent=2), encoding="utf-8")

    response = client.get("/api/jobs/")
    assert response.status_code == 200
    body = response.json()
    assert "jobs" in body
    assert len(body["jobs"]) == 1
    item = body["jobs"][0]
    assert item["id"] == job.job_id
    assert item["job_id"] == job.job_id
    assert item["match_label"] == "good"
    assert item["match_decision"] == "apply"


def test_search_jobs_endpoint(monkeypatch) -> None:
    async def _fake_search_jobs(
        search_term: str,
        location: str,
        results_wanted: int,
        sites=None,
        country_indeed=None,
    ):
        _ = location
        _ = results_wanted
        _ = sites
        _ = country_indeed
        return {
            "jobs": [{"title": f"{search_term} Engineer", "company": "Acme", "location": "Remote", "url": "x"}],
            "metadata": {"search_term": search_term, "location": "", "sites": ["linkedin"], "total_results": 1},
        }

    monkeypatch.setattr(jobs_module, "search_jobs", _fake_search_jobs)

    response = client.post("/api/jobs/search", json={"search_term": "Python"})
    assert response.status_code == 200
    body = response.json()
    assert body["jobs"][0]["title"] == "Python Engineer"


def test_list_jobs_supports_ui_status_aliases(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(jobs_module, "_jobs_dir", lambda: tmp_path)

    extracted = Job(
        url="https://example.org/job-1",
        title="Backend Engineer",
        company="Acme",
        status="extracted",
    )
    matched = Job(
        url="https://example.org/job-2",
        title="Data Engineer",
        company="Acme",
        status="matched",
    )
    (tmp_path / f"{extracted.job_id}.json").write_text(extracted.model_dump_json(indent=2), encoding="utf-8")
    (tmp_path / f"{matched.job_id}.json").write_text(matched.model_dump_json(indent=2), encoding="utf-8")

    response = client.get("/api/jobs/?status=new")
    assert response.status_code == 200
    items = response.json()["jobs"]
    assert len(items) == 1
    assert items[0]["pipeline_status"] == "extracted"
    assert items[0]["status"] == "new"


def test_list_jobs_skips_malformed_job_files(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(jobs_module, "_jobs_dir", lambda: tmp_path)
    (tmp_path / "broken.json").write_text("{not-json", encoding="utf-8")

    response = client.get("/api/jobs/")
    assert response.status_code == 200
    assert response.json()["jobs"] == []


def test_match_endpoint_returns_phase28_payload(monkeypatch) -> None:
    job = Job(url="https://example.org/job", title="Data Engineer", company="Acme")

    monkeypatch.setattr(jobs_module, "_load_job", lambda _job_id: job)
    monkeypatch.setattr(jobs_module, "_save_job", lambda _job: None)

    async def _fake_apply_phase28_match(_job: Job, _user_id: str, *, use_llm: bool):
        _ = use_llm
        _job.match_score = 87.5
        _job.raw_data["phase28_match"] = {"label": "good", "decision": "apply", "recommendation": "Good fit"}
        return {"label": "good", "decision": "apply", "score": 87.5}

    monkeypatch.setattr(jobs_module, "_apply_phase28_match", _fake_apply_phase28_match)

    response = client.post("/api/jobs/match", json={"job_id": job.job_id, "user_id": "default", "use_llm": False})
    assert response.status_code == 200
    body = response.json()
    assert body["phase28_match"]["score"] == 87.5
    assert body["match_label"] == "good"
    assert body["match_decision"] == "apply"


def test_cover_letter_endpoint_uses_phase28_generator(monkeypatch) -> None:
    job = Job(url="https://example.org/job", title="ML Engineer", company="Acme")

    monkeypatch.setattr(jobs_module, "_load_job", lambda _job_id: job)

    async def _fake_load_core_profile(_user_id: str):
        return UserProfile(
            profile_id="p1",
            user_id="u1",
            display_name="Test User",
            skills=[Skill(name="Python")],
        )

    async def _fake_generate_cover_letter(_profile, _jd, evidence=None, language: str = "en"):
        _ = evidence
        _ = language
        return "Generated cover letter"

    monkeypatch.setattr(jobs_module, "_load_core_profile", _fake_load_core_profile)
    monkeypatch.setattr(jobs_module, "generate_phase28_cover_letter", _fake_generate_cover_letter)

    response = client.post("/api/jobs/cover-letter", json={"job_id": job.job_id, "user_id": "default"})
    assert response.status_code == 200
    assert response.json()["cover_letter"] == "Generated cover letter"


def test_cover_letter_rejects_non_numeric_match_score() -> None:
    response = client.post(
        "/api/jobs/cover-letter",
        json={
            "user_id": "default",
            "job": {
                "title": "ML Engineer",
                "company": "Acme",
                "match_score": "not-a-number",
            },
        },
    )
    assert response.status_code == 400
    assert "Invalid numeric field 'match_score'" in response.json()["detail"]
