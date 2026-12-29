from __future__ import annotations

import pytest

from aria.plugins.job_apply.search import _infer_country_indeed, search_jobs


def test_infer_country_indeed_detects_germany() -> None:
    assert _infer_country_indeed("Berlin, Germany") == "germany"
    assert _infer_country_indeed("Munich") == "germany"


def test_infer_country_indeed_defaults_to_usa() -> None:
    assert _infer_country_indeed("") == "usa"
    assert _infer_country_indeed("Austin, TX") == "usa"


@pytest.mark.asyncio
async def test_search_jobs_passes_resolved_country(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def _fake_scrape_records(**kwargs):  # noqa: ANN003
        captured.update(kwargs)
        return [
            {
                "title": "Senior ML Engineer",
                "company_name": "Acme",
                "location": "Berlin, Germany",
                "job_url": "https://de.indeed.com/viewjob?jk=1",
                "site": "indeed",
                "description": "Python, ML, MLOps",
                "min_amount": None,
                "is_remote": False,
            },
        ]

    monkeypatch.setattr(
        "aria.plugins.job_apply.search._scrape_jobspy_records",
        _fake_scrape_records,
    )

    response = await search_jobs(
        search_term="Senior ML Engineer",
        location="Berlin, Germany",
        results_wanted=5,
        sites=["indeed"],
    )
    assert response["metadata"]["country_indeed"] == "germany"
    assert captured["country_indeed"] == "germany"
    assert response["jobs"][0]["source"] == "indeed"
