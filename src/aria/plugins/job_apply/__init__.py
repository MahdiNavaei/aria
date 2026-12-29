"""Job Apply Plugin for ARIA providing job search, matching, and application automation."""

from typing import Any, ClassVar

from aria.plugins.job_apply.extractor import JobExtractor
from aria.plugins.job_apply.matcher import JobMatcher
from aria.plugins.job_apply.models.job import ApplicationResult, Job, JobSource, JobStatus
from aria.plugins.job_apply.models.profile import ProfileManager, UserProfile
from aria.plugins.job_apply.service import JobApplyService

__all__ = [
    "ApplicationResult",
    "Job",
    "JobApplyPlugin",
    "JobApplyService",
    "JobExtractor",
    "JobMatcher",
    "JobSource",
    "JobStatus",
    "ProfileManager",
    "UserProfile",
]


class JobApplyPlugin:
    """Job Apply domain plugin for ARIA."""

    name = "job_apply"
    version = "1.0.0"

    capabilities: ClassVar[list[str]] = [
        "job.search",
        "job.extract",
        "job.match",
        "job.apply",
        "job.generate_cover_letter",
        "job.process",
    ]

    def __init__(self) -> None:
        """Initialize the plugin."""
        self.service: JobApplyService | None = None

    async def initialize(self, user_id: str = "default") -> None:
        """Initialize plugin with user profile."""
        self.service = JobApplyService(user_id)
        await self.service.initialize()

    async def execute(
        self, capability: str, parameters: dict[str, Any], context: dict[str, Any],
    ) -> Any:  # noqa: ANN401
        """Execute a capability."""
        if self.service is None:
            msg = "JobApplyPlugin not initialized"
            raise RuntimeError(msg)

        if capability == "job.extract":
            url = parameters.get("url")
            if not isinstance(url, str) or not url.strip():
                msg = "job.extract requires non-empty string parameter 'url'"
                raise ValueError(msg)
            return await self.service.extractor.extract_from_url(url)

        if capability == "job.match":
            job = parameters.get("job")
            if self.service._matcher is None:  # noqa: SLF001
                msg = "Job matcher not initialized"
                raise RuntimeError(msg)
            if job:
                score, reasons, _ = await self.service._matcher.match(job)  # noqa: SLF001
                return {"score": score, "reasons": reasons}
            msg = "job.match requires parameter 'job'"
            raise ValueError(msg)

        if capability == "job.apply":
            job = parameters.get("job")
            session_id = str(context.get("session_id", "default"))
            if job:
                return await self.service.apply_to_job(job, session_id)
            msg = "job.apply requires parameter 'job'"
            raise ValueError(msg)

        if capability == "job.process":
            url = parameters.get("url")
            if not isinstance(url, str) or not url.strip():
                msg = "job.process requires non-empty string parameter 'url'"
                raise ValueError(msg)
            auto_apply = parameters.get("auto_apply", False)
            session_id = str(context.get("session_id", "default"))
            return await self.service.process_job_url(url, auto_apply=auto_apply, session_id=session_id)

        if capability == "job.generate_cover_letter":
            job = parameters.get("job")
            template = parameters.get("template")
            if job:
                text = await self.service.generate_cover_letter(job, template=template)
                return {"cover_letter": text}
            msg = "job.generate_cover_letter requires parameter 'job'"
            raise ValueError(msg)

        if capability == "job.search":
            search_term = parameters.get("search_term", "")
            location = parameters.get("location", "")
            sites = parameters.get("sites")
            country_indeed = parameters.get("country_indeed")
            results_wanted = parameters.get("results_wanted", 20)
            if not isinstance(search_term, str) or not search_term.strip():
                msg = "job.search requires non-empty string parameter 'search_term'"
                raise ValueError(msg)
            try:
                normalized_results = max(1, min(200, int(results_wanted)))
            except (TypeError, ValueError):
                normalized_results = 20
            normalized_sites: list[str] | None = None
            if isinstance(sites, list):
                normalized_sites = [str(item).strip().lower() for item in sites if str(item).strip()]
            try:
                from aria.plugins.job_apply.search import search_jobs  # noqa: PLC0415
                return await search_jobs(
                    search_term=search_term,
                    location=location,
                    results_wanted=normalized_results,
                    sites=normalized_sites,
                    country_indeed=str(country_indeed).strip() if country_indeed is not None else None,
                )
            except ImportError:
                return {"error": "python-jobspy not installed. pip install python-jobspy"}

        msg = f"Unknown capability: {capability}"
        raise ValueError(msg)

    def get_brain_tools(self) -> list[dict]:
        """Get tool definitions for Brain."""
        return [
            {
                "name": "job.process",
                "description": (
                    "Process a job URL: extract info, match with profile, optionally apply"
                ),
                "parameters": {
                    "url": {"type": "string", "description": "Job posting URL"},
                    "auto_apply": {"type": "boolean", "default": False},
                },
            },
            {
                "name": "job.extract",
                "description": "Extract job information from URL",
                "parameters": {"url": {"type": "string", "description": "Job posting URL"}},
            },
            {
                "name": "job.apply",
                "description": "Apply to a matched job",
                "parameters": {"job": {"type": "object", "description": "Job object to apply"}},
            },
        ]


def register_plugin() -> JobApplyPlugin:
    """Register plugin with ARIA."""
    return JobApplyPlugin()
