from __future__ import annotations

import pytest

from aria.plugins.job_apply import JobApplyPlugin


class _FakeExtractor:
    async def extract_from_url(self, url: str):
        return {"url": url}


class _FakeMatcher:
    async def match(self, job):  # noqa: ANN001
        return 90.0, ["good"], []


class _FakeService:
    def __init__(self) -> None:
        self.extractor = _FakeExtractor()
        self._matcher = _FakeMatcher()

    async def apply_to_job(self, job, session_id: str):  # noqa: ANN001
        return {"job": job, "session_id": session_id}

    async def process_job_url(self, url: str, *, auto_apply: bool, session_id: str):  # noqa: FBT001
        return {"url": url, "auto_apply": auto_apply, "session_id": session_id}

    async def generate_cover_letter(self, job, *, template=None):  # noqa: ANN001
        return f"cover-letter-for:{job}:{template}"


@pytest.mark.asyncio
async def test_execute_requires_initialization() -> None:
    plugin = JobApplyPlugin()
    with pytest.raises(RuntimeError, match="not initialized"):
        await plugin.execute("job.extract", {"url": "https://example.com/job"}, {})


@pytest.mark.asyncio
async def test_execute_validates_required_url() -> None:
    plugin = JobApplyPlugin()
    plugin.service = _FakeService()
    with pytest.raises(ValueError, match="requires non-empty string parameter 'url'"):
        await plugin.execute("job.extract", {"url": ""}, {})


@pytest.mark.asyncio
async def test_execute_generates_cover_letter_with_required_job() -> None:
    plugin = JobApplyPlugin()
    plugin.service = _FakeService()
    response = await plugin.execute(
        "job.generate_cover_letter",
        {"job": "job-1", "template": "tmpl"},
        {},
    )
    assert response["cover_letter"] == "cover-letter-for:job-1:tmpl"

