import pytest

from aria.adapters.ml.adapter import MLAdapter
from aria.core.hand.capability import Capability, ExecutionContext


@pytest.mark.asyncio
async def test_match_job_parses_json() -> None:
    adapter = MLAdapter()

    result = await adapter.execute(
        Capability.ML_MATCH_JOB,
        {
            "job_data": {"title": "Dev", "company": "Acme", "skills_required": ["Python"]},
            "profile": {"skills": ["Python"], "email": "python@example.com"},
        },
        ExecutionContext(session_id="s1", domain="job_apply"),
    )

    assert result.success
    assert result.data["deterministic_mode"] is True
    assert result.data["score"] >= 0
    assert result.data["recommendation"]


@pytest.mark.asyncio
async def test_match_job_fallback_on_invalid_json() -> None:
    adapter = MLAdapter()

    result = await adapter.execute(
        Capability.ML_MATCH_JOB,
        {"job_data": {"title": "Dev", "company": "Acme"}, "profile": {}},
        ExecutionContext(session_id="s1", domain="job_apply"),
    )

    assert result.success
    assert result.data["deterministic_mode"] is True
    assert result.data["score"] >= 0


@pytest.mark.asyncio
async def test_unknown_capability_returns_failure() -> None:
    adapter = MLAdapter()

    result = await adapter.execute(
        Capability.WEB_CLICK,
        {},
        ExecutionContext(session_id="s1", domain="job_apply"),
    )

    assert result.success is False
    assert result.error is not None
