"""Job endpoints for search, matching, cover letter, and application."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from aria.api.job_storage import principal_job_path, principal_jobs_dir
from aria.config import get_settings
from aria.core.hand.guards import SSRFGuard
from aria.core.policy_wall import rules as policy_rules
from aria.core.policy_wall.domain_override_store import get_policy_wall_domain_override_store
from aria.core.matching import JDExtraction, generate_cover_letter as generate_phase28_cover_letter, match_job
from aria.core.user_context.manager import get_loaded_context
from aria.core.user_context.schema import (
    Education as CoreEducation,
    Experience as CoreExperience,
    JobPreferences as CoreJobPreferences,
    Location as CoreLocation,
    Skill as CoreSkill,
    UserProfile as CoreUserProfile,
)
from aria.plugins.job_apply import JobApplyService
from aria.plugins.job_apply.extractor import JobExtractor
from aria.plugins.job_apply.models.job import ApplicationResult, Job, JobStatus
from aria.plugins.job_apply.models.profile import ProfileManager, UserProfile as PluginUserProfile
from aria.plugins.job_apply.search import search_jobs
from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


class JobExtractRequest(BaseModel):
    """Job extraction request payload."""

    url: str
    run_matching: bool = True
    use_llm: bool = True


class JobSearchRequest(BaseModel):
    """Job search request payload."""

    search_term: str
    location: str = ""
    sites: list[str] | None = None
    country_indeed: str | None = None
    results_wanted: int = Field(default=20, ge=1, le=200)


class JobApplyRequest(BaseModel):
    """Job apply request payload."""

    job_id: str
    auto_fill: bool = True


class JobMatchRequest(BaseModel):
    """Request payload for phase-28 matching."""

    job_id: str
    use_llm: bool = True


class JobCoverLetterRequest(BaseModel):
    """Cover letter generation request payload."""

    job_id: str | None = None
    job: dict[str, Any] | None = None
    template: str | None = None
    language: str = "en"


@router.post("/search")
async def search_jobs_endpoint(request: JobSearchRequest) -> dict[str, Any]:
    """Search jobs across configured platforms."""
    return await search_jobs(
        search_term=request.search_term,
        location=request.location,
        results_wanted=request.results_wanted,
        sites=request.sites,
        country_indeed=request.country_indeed,
    )


@router.post("/extract")
async def extract_job(request: JobExtractRequest, http_request: Request) -> dict[str, Any]:
    """Extract a job for the authenticated principal."""
    user_id = http_request.state.principal.user_id
    _validate_extract_url(request.url)
    if "example.com" in request.url:
        raise HTTPException(status_code=400, detail="Example URL not supported")

    extractor = JobExtractor()
    job = await extractor.extract_from_url(request.url)

    if not job:
        raise HTTPException(status_code=400, detail="Failed to extract job")

    phase28_match = None
    if request.run_matching:
        phase28_match = await _apply_phase28_match(job, user_id, use_llm=request.use_llm)

    _save_job(job, user_id)

    payload = _serialize_job_for_api(job)
    if phase28_match is not None:
        payload["phase28_match"] = phase28_match
    return payload


@router.post("/match")
async def match_job_endpoint(request: JobMatchRequest, http_request: Request) -> dict[str, Any]:
    """Run phase-28 matching on one of the authenticated principal's jobs."""
    user_id = http_request.state.principal.user_id
    job = _load_job(request.job_id, user_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    phase28_match = await _apply_phase28_match(job, user_id, use_llm=request.use_llm)
    if phase28_match is None:
        raise HTTPException(status_code=404, detail="No compatible profile found for matching")

    _save_job(job, user_id)
    payload = _serialize_job_for_api(job)
    payload["phase28_match"] = phase28_match
    return payload


@router.post("/cover-letter")
async def generate_cover_letter_endpoint(
    request: JobCoverLetterRequest,
    http_request: Request,
) -> dict[str, str]:
    """Generate a cover letter using only the authenticated principal's profile."""
    user_id = http_request.state.principal.user_id
    if request.job_id:
        job = _load_job(request.job_id, user_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
    elif request.job:
        try:
            job = _coerce_job(request.job)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    else:
        raise HTTPException(status_code=400, detail="Either job_id or job payload is required")

    core_profile = await _load_core_profile(user_id)
    if core_profile is not None:
        jd = _job_to_jd(job)
        cover_letter = await generate_phase28_cover_letter(
            core_profile,
            jd,
            evidence=None,
            language=request.language,
        )
        return {"cover_letter": cover_letter}

    service = JobApplyService(user_id=user_id)
    try:
        await service.initialize()
        cover_letter = await service.generate_cover_letter(job, template=request.template)
        return {"cover_letter": cover_letter}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/apply")
async def apply_to_job(request: JobApplyRequest, http_request: Request) -> dict[str, Any]:
    """Apply to a stored job using the authenticated principal's profile."""
    user_id = http_request.state.principal.user_id
    job = _load_job(request.job_id, user_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    # No task-scoped HITL approval is currently wired to this endpoint. Do not
    # initialize the shared browser or submit externally; preserve the prepared job.
    service = JobApplyService(user_id=user_id)
    owner_tag = principal_jobs_dir(get_settings().job_apply.jobs_dir, user_id).name[:16]
    session_id = f"job_{owner_tag}_{job.job_id}"
    result = await service.apply_to_job(job, session_id)

    if isinstance(result, ApplicationResult):
        if result.method == "approval_required":
            return result.model_dump(mode="json")
        if result.success:
            job.mark_applied(result.method)
        else:
            job.mark_failed(result.error or "Failed to apply")
        _save_job(job, user_id)
        return result.model_dump(mode="json")

    raise HTTPException(status_code=500, detail="Failed to apply")


@router.get("/")
async def list_jobs(request: Request, status: str | None = None, limit: int = 50) -> dict:
    """List only jobs belonging to the authenticated principal."""
    jobs_dir = _jobs_dir(request.state.principal.user_id)
    jobs_dir.mkdir(parents=True, exist_ok=True)
    jobs: list[Job] = []
    allowed_statuses = _expand_status_filter(status)

    for path in jobs_dir.glob("*.json"):
        try:
            job = Job.model_validate_json(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to parse job file", path=str(path), error=str(exc))
            continue
        if allowed_statuses is not None and job.status.value not in allowed_statuses:
            continue
        jobs.append(job)

    jobs.sort(key=lambda item: item.discovered_at or datetime.min.replace(tzinfo=UTC), reverse=True)
    serialized = [_serialize_job_for_api(job) for job in jobs[:limit]]
    return {"jobs": serialized}


def _validate_extract_url(url: str) -> None:
    """Apply URL syntax, SSRF, and server domain policy before any network fetch."""
    raw_url = str(url or "").strip()
    try:
        parsed = urlsplit(raw_url)
        domain = policy_rules.canonical_domain(raw_url)
        ssrf_allowed = SSRFGuard.evaluate(raw_url).allowed
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid job URL") from exc
    if parsed.scheme.lower() not in {"http", "https"} or not domain:
        raise HTTPException(status_code=400, detail="Invalid job URL")
    if not ssrf_allowed:
        raise HTTPException(status_code=403, detail="Job URL targets a blocked local or private destination")

    config_domains = list(get_settings().policy_wall.allowlist.domains)
    overrides = get_policy_wall_domain_override_store().snapshot()
    allowed_domains = config_domains + list(overrides.allow_domains)
    if not allowed_domains or not policy_rules.is_domain_allowlisted(raw_url, allowed_domains):
        raise HTTPException(status_code=403, detail="Job URL domain is not allowlisted")


def _jobs_dir(user_id: str) -> Path:
    """Return an opaque, principal-specific job directory."""
    return principal_jobs_dir(get_settings().job_apply.jobs_dir, user_id)


def _job_path(job_id: str, user_id: str) -> Path | None:
    """Resolve a job ID inside one principal's directory, rejecting traversal."""
    return principal_job_path(get_settings().job_apply.jobs_dir, user_id, job_id)


def _save_job(job: Job, user_id: str) -> None:
    path = _job_path(job.job_id, user_id)
    if path is None:
        raise ValueError("Invalid job ID")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(job.model_dump_json(indent=2), encoding="utf-8")


def _load_job(job_id: str, user_id: str) -> Job | None:
    path = _job_path(job_id, user_id)
    if path is None:
        return None
    if not path.exists():
        return None
    try:
        return Job.model_validate_json(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load job payload", job_id=job_id, path=str(path), error=str(exc))
        return None


def _serialize_job_for_api(job: Job) -> dict[str, Any]:
    payload = job.model_dump(mode="json")
    payload["id"] = job.job_id
    payload["pipeline_status"] = job.status.value
    payload["status"] = _status_for_ui(job.status.value)
    payload["created_at"] = job.discovered_at.isoformat() if job.discovered_at else None

    phase28 = (job.raw_data or {}).get("phase28_match") or {}
    payload["match_label"] = phase28.get("label")
    payload["match_decision"] = phase28.get("decision")
    payload["hard_filters_passed"] = phase28.get("hard_filters_passed")
    payload["top_matches"] = phase28.get("top_matches", [])
    payload["missing_critical"] = phase28.get("missing_critical", [])
    payload["red_flags"] = phase28.get("red_flags", [])
    payload["recommendation"] = phase28.get("recommendation")
    payload["evidence_ref"] = phase28.get("evidence_ref")

    return payload


async def _apply_phase28_match(job: Job, user_id: str, *, use_llm: bool) -> dict[str, Any] | None:
    profile = await _load_core_profile(user_id)
    if profile is None:
        logger.info("Skipping phase-28 match: no compatible profile found", user_id=user_id)
        return None

    jd = _job_to_jd(job)
    result = await match_job(profile, jd, use_llm=use_llm)

    phase28_payload = {
        "score": result.score,
        "label": result.label.value,
        "decision": result.decision.value,
        "evidence_ref": result.evidence_ref,
        "hard_filters_passed": result.hard_filters_passed,
        "top_matches": result.top_matches,
        "missing_critical": result.missing_critical,
        "red_flags": result.red_flags,
        "recommendation": result.recommendation,
        "evaluated_at": datetime.now(tz=UTC).isoformat(),
    }

    job.match_score = result.score
    job.match_reasons = list(dict.fromkeys(result.top_matches + [result.recommendation]))
    job.rejection_reasons = list(dict.fromkeys(result.red_flags + result.missing_critical))
    job.status = JobStatus.REJECTED if result.decision.value == "skip" else JobStatus.MATCHED
    job.last_updated = datetime.now(tz=UTC)
    job.raw_data = dict(job.raw_data or {})
    job.raw_data["phase28_match"] = phase28_payload

    return phase28_payload


async def _load_core_profile(user_id: str) -> CoreUserProfile | None:
    try:
        manager = await get_loaded_context(user_id)
        if manager.profile is not None:
            return manager.profile
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed loading profile from user_context", user_id=user_id, error=str(exc))

    plugin_profile = _load_plugin_profile(user_id)
    if plugin_profile is not None:
        return _plugin_profile_to_core(plugin_profile, user_id)

    return None


def _load_plugin_profile(user_id: str) -> PluginUserProfile | None:
    manager = ProfileManager(Path(get_settings().job_apply.profiles_dir))
    return manager.get_profile(user_id)


def _plugin_profile_to_core(profile: PluginUserProfile, user_id: str) -> CoreUserProfile:
    location = None
    if profile.location:
        location = CoreLocation(
            city=profile.location,
            country="US",
            acceptable_locations=[profile.location],
            remote_preference="flexible",
        )

    skills = [CoreSkill(name=name) for name in profile.skills]

    experiences = [
        CoreExperience(
            company=exp.company,
            title=exp.title,
            start_date=exp.start_date.isoformat(),
            end_date=exp.end_date.isoformat() if exp.end_date else None,
            description=exp.description or None,
            skills_used=exp.skills_used,
        )
        for exp in profile.experiences
    ]

    education = [
        CoreEducation(
            institution=edu.institution,
            degree=edu.degree,
            field_of_study=edu.field,
        )
        for edu in profile.education
    ]

    prefs = profile.preferences
    job_prefs = CoreJobPreferences(
        target_roles=list(prefs.titles),
        target_industries=list(prefs.industries),
        seniority_levels=[profile.experience_level.value],
        exclude_keywords=list(prefs.exclude_keywords),
        needs_sponsorship=False,
    )

    return CoreUserProfile(
        profile_id=f"profile_{user_id}",
        user_id=user_id,
        display_name=profile.full_name,
        headline=profile.headline or None,
        summary=profile.summary or None,
        email=profile.email,
        phone=profile.phone,
        linkedin_url=profile.linkedin_url,
        github_url=profile.github_url,
        portfolio_url=profile.portfolio_url,
        location=location,
        skills=skills,
        experience=experiences,
        education=education,
        job_preferences=job_prefs,
    )


def _job_to_jd(job: Job) -> JDExtraction:
    location = job.location or ""
    remote = "remote" in location.lower()
    return JDExtraction(
        job_id=job.job_id,
        url=job.url,
        title=job.title,
        company=job.company,
        location=job.location,
        remote=remote,
        required_skills=_to_string_list(job.requirements),
        preferred_skills=[],
        education_level=None,
        education_field=None,
        seniority=job.experience_level,
        job_type=job.job_type,
        industry=job.industry,
        salary_min=float(job.salary.min_amount) if job.salary and job.salary.min_amount is not None else None,
        salary_max=float(job.salary.max_amount) if job.salary and job.salary.max_amount is not None else None,
        salary_currency=job.salary.currency if job.salary else None,
        description_text=job.description,
    )


def _coerce_job(payload: dict[str, Any]) -> Job:
    if not isinstance(payload, dict):
        raise ValueError("Invalid job payload")

    title = str(payload.get("title") or "").strip()
    company = str(payload.get("company") or "").strip()
    if not title or not company:
        raise ValueError("Job payload must include title and company")

    job_id = str(payload.get("job_id") or payload.get("id") or uuid4().hex)
    url = str(payload.get("url") or f"https://local.jobs/{job_id}")
    requirements = payload.get("requirements") or payload.get("required_skills") or []

    match_score = _to_optional_float(payload.get("match_score"), field_name="match_score")

    return Job(
        job_id=job_id,
        url=url,
        title=title,
        company=company,
        location=payload.get("location"),
        description=str(payload.get("description") or payload.get("description_text") or ""),
        requirements=_to_string_list(requirements),
        job_type=payload.get("job_type"),
        experience_level=payload.get("experience_level") or payload.get("seniority"),
        industry=payload.get("industry"),
        status=JobStatus.EXTRACTED,
        match_score=match_score,
        raw_data={},
    )


def _to_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(value)]


def _to_optional_float(value: Any, *, field_name: str) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        msg = f"Invalid numeric field '{field_name}': {value!r}"
        raise ValueError(msg) from exc


def _status_for_ui(status: str) -> str:
    if status in {"discovered", "extracted", "queued", "applying"}:
        return "new"
    if status in {"matching", "matched"}:
        return "matched"
    if status in {"failed", "skipped", "rejected"}:
        return "rejected"
    return status


def _expand_status_filter(status: str | None) -> set[str] | None:
    if status is None:
        return None
    if status == "new":
        return {"discovered", "extracted", "queued", "applying"}
    if status == "matched":
        return {"matching", "matched"}
    if status == "rejected":
        return {"failed", "skipped", "rejected"}
    return {status}
