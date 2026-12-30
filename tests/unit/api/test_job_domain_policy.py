"""Job extraction rejects blocked and unavailable domain policy before fetching."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from aria.api.routes import jobs
from aria.core.policy_wall.domain_override_store import PolicyWallDomainOverrideStore


@pytest.mark.asyncio
@pytest.mark.parametrize(("corrupt", "expected"), [(False, 403), (True, 503)])
async def test_job_extract_stops_before_extractor(monkeypatch, tmp_path: Path, corrupt: bool, expected: int):
    path = tmp_path / "policy.json"
    store = PolicyWallDomainOverrideStore(path)
    store.add_domain_to_blocklist("blocked.example")
    if corrupt:
        path.write_text("{", encoding="utf-8")
    monkeypatch.setattr(jobs, "get_policy_wall_domain_override_store", lambda **kwargs: store)
    settings = jobs.get_settings()
    monkeypatch.setattr(settings.policy_wall.allowlist, "domains", ["blocked.example"])
    monkeypatch.setattr(jobs, "JobExtractor", lambda: pytest.fail("network extractor invoked"))
    request = jobs.JobExtractRequest(url="https://blocked.example/job")
    http_request = SimpleNamespace(state=SimpleNamespace(principal=SimpleNamespace(user_id="fixture")))
    with pytest.raises(HTTPException) as exc:
        await jobs.extract_job(request, http_request)
    assert exc.value.status_code == expected
