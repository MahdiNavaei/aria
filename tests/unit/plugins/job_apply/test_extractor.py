from datetime import datetime

import pytest

from aria.plugins.job_apply.extractor import JobExtractor, _parse_date
from aria.plugins.job_apply.models.job import JobSource, JobStatus


def test_parse_date_valid_and_invalid() -> None:
    assert _parse_date("2024-01-10") == datetime.fromisoformat("2024-01-10")
    assert _parse_date("not-a-date") is None


def test_create_job_sets_source_and_salary() -> None:
    extractor = JobExtractor()
    data = {
        "title": "Engineer",
        "company": "Acme",
        "salary_min": 50000,
        "salary_max": 70000,
        "salary_currency": "USD",
    }

    job = extractor._create_job(data, "https://linkedin.com/jobs/123", "raw")

    assert job.source == JobSource.LINKEDIN
    assert job.salary is not None
    assert job.status == JobStatus.EXTRACTED


def test_create_job_coerces_none_and_string_payloads() -> None:
    extractor = JobExtractor()
    data = {
        "title": None,
        "company": None,
        "location": 123,
        "description": None,
        "requirements": "python;fastapi\nllm",
        "responsibilities": None,
        "benefits": ["remote", "", None],
        "salary_min": "50,000 USD",
        "salary_max": "70000",
    }

    job = extractor._create_job(data, "https://de.indeed.com/viewjob?jk=1", "raw")

    assert job.title == "Unknown"
    assert job.company == "Unknown"
    assert job.location == "123"
    assert job.description == ""
    assert job.requirements == ["python", "fastapi", "llm"]
    assert job.responsibilities == []
    assert job.benefits == ["remote"]
    assert job.salary is not None
    assert job.salary.min_amount == 50000
    assert job.salary.max_amount == 70000


@pytest.mark.asyncio
async def test_extract_from_url_falls_back_to_browser_prefilled_data() -> None:
    extractor = JobExtractor()

    async def _fail_crawl4ai(_url: str) -> str:
        raise RuntimeError("playwright missing")

    async def _browser_fallback(_url: str) -> tuple[str, dict]:
        return (
            "Senior AI Engineer role in Berlin with Python and LLM systems",
            {
                "title": "Senior AI Engineer",
                "company": "Acme AI",
                "location": "Berlin",
                "description": "Build production AI systems",
            },
        )

    async def _llm_returns_none(_markdown: str, _url: str):
        return None

    extractor._crawl_with_crawl4ai = _fail_crawl4ai  # type: ignore[method-assign]
    extractor._crawl_with_browser_fallback = _browser_fallback  # type: ignore[method-assign]
    extractor._extract_with_llm = _llm_returns_none  # type: ignore[method-assign]

    job = await extractor.extract_from_url("https://de.indeed.com/rc/clk?jk=abc")
    assert job is not None
    assert job.title == "Senior AI Engineer"
    assert job.company == "Acme AI"
    assert job.source == JobSource.INDEED
    assert job.status == JobStatus.EXTRACTED


@pytest.mark.asyncio
async def test_extract_from_url_merges_prefilled_fields_into_llm_payload() -> None:
    extractor = JobExtractor()

    async def _crawl4ai(_url: str) -> str:
        return ""

    async def _browser_fallback(_url: str) -> tuple[str, dict]:
        return (
            "backup text",
            {
                "title": "ML Engineer",
                "company": "Fallback Corp",
                "location": "Munich",
                "description": "Fallback description",
            },
        )

    async def _llm_partial(_markdown: str, _url: str) -> dict:
        return {"title": "", "company": "", "description": "LLM description"}

    extractor._crawl_with_crawl4ai = _crawl4ai  # type: ignore[method-assign]
    extractor._crawl_with_browser_fallback = _browser_fallback  # type: ignore[method-assign]
    extractor._extract_with_llm = _llm_partial  # type: ignore[method-assign]

    job = await extractor.extract_from_url("https://example.com/jobs/123")
    assert job is not None
    assert job.title == "ML Engineer"
    assert job.company == "Fallback Corp"
    assert job.description == "LLM description"
