"""Job apply service orchestrating extraction, matching, and apply."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from aria.adapters.browser.form_filler import FormFiller
from aria.config import get_settings
from aria.core.hand import get_hand
from aria.core.hand.capability import Capability
from aria.core.memory import MemoryManager
from aria.models.events import EventType
from aria.plugins.job_apply.extractor import JobExtractor
from aria.plugins.job_apply.matcher import JobMatcher
from aria.plugins.job_apply.models.job import ApplicationResult, Job, JobStatus
from aria.plugins.job_apply.models.profile import (
    Education as PluginEducation,
    Experience as PluginExperience,
    ExperienceLevel,
    JobPreferences,
    ProfileManager,
    UserProfile,
)
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

try:
    from vendor.aihawk.aria_extensions import (
        AIHawkEventHooks,
        AIHawkHITL,
        ProfileAdapter,
    )

    AIHAWK_AVAILABLE = True
except ImportError:
    AIHAWK_AVAILABLE = False

logger = get_logger(__name__)


class JobApplyService:
    """Main service for job application automation."""

    def __init__(self, user_id: str = "default") -> None:
        """Initialize job apply service for a user."""
        self.user_id = user_id
        self.extractor = JobExtractor()
        self._profile: UserProfile | None = None
        self._matcher: JobMatcher | None = None
        self._hand = None
        self._form_filler: FormFiller | None = None
        self._memory: MemoryManager | None = None
        settings = get_settings()
        self._min_score = settings.job_apply.matching.min_score

        self._aihawk_enabled = AIHAWK_AVAILABLE and settings.vendor.aihawk.enabled
        self._aihawk_settings = settings.vendor.aihawk
        self._aihawk_profile_adapter: ProfileAdapter | None = None
        self._aihawk_hitl: AIHawkHITL | None = None
        self._aihawk_hooks: AIHawkEventHooks | None = None
        self._aihawk_apply_count = 0

        if self._aihawk_enabled:
            self._aihawk_profile_adapter = ProfileAdapter()
            self._aihawk_hitl = AIHawkHITL(hitl_callback=self._handle_aihawk_hitl)
            self._aihawk_hooks = AIHawkEventHooks()
            logger.info("AIHawk integration enabled")

    async def initialize(self, profile: UserProfile | None = None) -> None:
        """Initialize service with user profile."""
        if profile:
            self._profile = profile
        else:
            profiles_dir = self._resolve_profile_storage_dir()
            manager = ProfileManager(profiles_dir)
            loaded_profile: UserProfile | None = None
            try:
                loaded_profile = manager.get_profile(self.user_id)
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed to load stored job_apply profile; will rebuild from user context",
                    user=self.user_id,
                    path=str(profiles_dir / f"{self.user_id}.json"),
                    error=str(exc),
                )

            self._profile = loaded_profile
            if self._profile is None:
                self._profile = await self._load_profile_from_user_context()
                if self._profile is not None:
                    try:
                        manager.save_profile(self._profile, self.user_id)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning(
                            "Failed to persist job_apply profile snapshot",
                            user=self.user_id,
                            path=str(profiles_dir / f"{self.user_id}.json"),
                            error=str(exc),
                        )

        if not self._profile:
            msg = f"No profile found for user: {self.user_id}"
            raise ValueError(msg)

        self._matcher = JobMatcher(self._profile)
        self._hand = await get_hand()

        browser = self._hand.browser_adapter
        if browser is None:
            msg = "Browser adapter not available"
            raise RuntimeError(msg)
        self._form_filler = FormFiller(browser)

        logger.info("JobApplyService initialized", user=self.user_id)

    async def process_job_url(
        self,
        url: str,
        *,
        auto_apply: bool = False,
        session_id: str | None = None,
    ) -> Job | None:
        """Process a job URL through the full pipeline."""
        session_id = session_id or f"job_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
        self._memory = MemoryManager(session_id, self.user_id)

        logger.info("Extracting job", url=url)
        job = await self.extractor.extract_from_url(url)

        if not job:
            logger.error("Failed to extract job", url=url)
            return None

        await self._record_memory_observation(
            {"action": "job_extracted", "job_title": job.title, "company": job.company},
            source="extractor",
        )

        if self._matcher is None:
            msg = "Matcher not initialized"
            raise RuntimeError(msg)

        logger.info("Matching job", job_id=job.job_id, title=job.title)
        score, reasons, rejections = await self._matcher.match(job)
        job.update_match(score, reasons, min_score=self._min_score)

        await self._record_memory_observation(
            {"action": "job_matched", "score": score, "reasons": reasons},
            source="matcher",
        )

        if job.status == JobStatus.REJECTED:
            logger.info("Job rejected", job_id=job.job_id, reasons=rejections)
            return job

        logger.info("Job matched", job_id=job.job_id, score=score, title=job.title)

        if auto_apply and job.status == JobStatus.MATCHED:
            job.status = JobStatus.QUEUED
            result = await self.apply_to_job(job, session_id)
            if result.success:
                job.mark_applied(result.method)
            elif result.method == "approval_required":
                job.status = JobStatus.QUEUED
            else:
                job.mark_failed(result.error or "Unknown error")

        await self._save_memory_experience(
            goal=f"Process job: {job.title} at {job.company}",
            actions=[
                {"action": "extract", "url": url},
                {"action": "match", "score": score},
                {"action": "apply" if auto_apply else "queue", "status": job.status.value},
            ],
            outcome=job.status.value,
            domain="job_apply",
        )

        return job

    async def apply_to_job(self, job: Job, session_id: str) -> ApplicationResult:
        """Apply to a specific job."""
        # R&D-6.3: Deduplication check
        if job.status == JobStatus.APPLIED:
            logger.info("Job already applied, skipping", job_id=job.job_id)
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="skipped",
                error="Already applied to this job",
            )

        # External submissions require a task-scoped, request-bound HITL approval.
        # The standalone job-apply endpoint currently has no such approval handoff, so
        # fail closed before navigation, form filling, or any browser side effect.
        logger.warning(
            "Job application submission blocked: scoped human approval is unavailable",
            job_id=job.job_id,
            owner_id=self.user_id,
        )
        return ApplicationResult(
            job_id=job.job_id,
            success=False,
            method="approval_required",
            error="External job submission is disabled until a task-scoped HITL approval is available.",
        )

        logger.info("Starting application", job_id=job.job_id, url=job.url)
        job.status = JobStatus.APPLYING

        await _emit_event(
            EventType.HAND_EXECUTION_STARTED,
            {"action": "apply", "job_id": job.job_id, "job_title": job.title},
        )

        try:
            result = await self._hand.execute(
                Capability.WEB_NAVIGATE,
                {"url": job.url},
                self._hand_context(session_id, expected_url=job.url),
            )

            if not result.success:
                return ApplicationResult(
                    job_id=job.job_id,
                    success=False,
                    method="navigate",
                    error=result.error,
                )

            await self._safe_capture_screenshot(session_id)

            if "linkedin.com" in job.url:
                return await self._apply_linkedin(job, session_id)

            return await self._apply_generic(job, session_id)

        except Exception as exc:
            logger.exception("Application failed", job_id=job.job_id)
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="error",
                error=str(exc),
            )

    async def _apply_linkedin(self, job: Job, session_id: str) -> ApplicationResult:
        if self._aihawk_enabled:
            aihawk_result = await self._apply_linkedin_aihawk(job, session_id)
            if aihawk_result is not None:
                return aihawk_result

        return await self._apply_linkedin_dom(job, session_id)

    async def _apply_linkedin_aihawk(
        self,
        job: Job,
        session_id: str,
    ) -> ApplicationResult | None:
        if not self._aihawk_enabled:
            return None
        if self._profile is None or self._form_filler is None:
            msg = "Profile or form filler not initialized"
            raise RuntimeError(msg)
        if self._aihawk_profile_adapter is None:
            logger.warning("AIHawk profile adapter not available")
            return None

        if self._aihawk_hooks:
            await self._aihawk_hooks.on_job_found(
                job_id=job.job_id,
                title=job.title,
                company=job.company,
                url=job.url,
            )

        try:
            if await self._needs_linkedin_login():
                if self._aihawk_hitl is None:
                    return ApplicationResult(
                        job_id=job.job_id,
                        success=False,
                        method="aihawk_login",
                        error="LinkedIn login required but HITL not configured",
                    )

                login_result = await self._aihawk_hitl.request_login(
                    platform="linkedin",
                    context={"job_url": job.url, "job_id": job.job_id},
                )
                if not login_result.get("success"):
                    return ApplicationResult(
                        job_id=job.job_id,
                        success=False,
                        method="aihawk_login",
                        error=login_result.get("error")
                        or "LinkedIn login required but not completed",
                    )

            if self._aihawk_hooks:
                await self._aihawk_hooks.on_application_started(job_id=job.job_id)

            aihawk_profile = self._aihawk_profile_adapter.to_aihawk_profile(self._profile)
            result = await self._execute_aihawk_apply(
                job=job,
                session_id=session_id,
                profile=aihawk_profile,
            )

            if self._aihawk_hooks:
                await self._aihawk_hooks.on_application_completed(
                    job_id=job.job_id,
                    success=result.success,
                    details=result.model_dump(),
                )

            return result
        except Exception as exc:  # noqa: BLE001
            logger.exception("AIHawk apply failed", job_id=job.job_id)
            if self._aihawk_hooks:
                await self._aihawk_hooks.on_application_completed(
                    job_id=job.job_id,
                    success=False,
                    details={"error": str(exc)},
                )
            return None

    async def _apply_linkedin_dom(self, job: Job, session_id: str) -> ApplicationResult:
        result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"text": "Easy Apply"},
            self._hand_context(session_id),
        )

        if not result.success:
            result = await self._hand.execute(
                Capability.WEB_CLICK,
                {"text": "Apply"},
                self._hand_context(session_id),
            )

        if not result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="linkedin_easy_apply",
                error="Could not find Apply button",
            )

        if self._profile is None or self._form_filler is None:
            msg = "Profile or form filler not initialized"
            raise RuntimeError(msg)

        first_name, last_name = self._split_profile_name()
        form_data = {
            "First name": first_name,
            "Last name": last_name,
            "Email": self._profile.email,
            "Phone": self._profile.phone or "",
            "LinkedIn": self._profile.linkedin_url or "",
        }

        await self._form_filler.fill_form(form_data)

        if self._profile.resume_path:
            await self._hand.execute(
                Capability.WEB_UPLOAD,
                {
                    "selector": "input[type='file']",
                    "file_path": str(self._profile.resume_path),
                },
                self._hand_context(session_id),
            )

        submit_result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"text": "Submit application"},
            self._hand_context(session_id),
        )

        screenshot_ref = await self._safe_capture_screenshot(session_id)

        return ApplicationResult(
            job_id=job.job_id,
            success=submit_result.success,
            method="linkedin_easy_apply",
            screenshot_ref=screenshot_ref,
            error=submit_result.error if not submit_result.success else None,
        )

    async def _execute_aihawk_apply(
        self,
        job: Job,
        session_id: str,
        profile: dict[str, Any],
    ) -> ApplicationResult:
        if self._form_filler is None:
            msg = "Form filler not initialized"
            raise RuntimeError(msg)

        if self._aihawk_settings.max_applications_per_session > 0:
            if self._aihawk_apply_count >= self._aihawk_settings.max_applications_per_session:
                return ApplicationResult(
                    job_id=job.job_id,
                    success=False,
                    method="aihawk_easy_apply",
                    error="AIHawk session application limit reached",
                )

        await asyncio.sleep(self._aihawk_settings.apply_delay_seconds)

        apply_result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"selector": "[data-control-name='jobdetails_topcard_inapply']"},
            self._hand_context(session_id),
        )

        if not apply_result.success and not self._aihawk_settings.easy_apply_only:
            apply_result = await self._hand.execute(
                Capability.WEB_CLICK,
                {"text": "Easy Apply"},
                self._hand_context(session_id),
            )

        if not apply_result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="aihawk_easy_apply",
                error=apply_result.error or "Easy Apply button not found",
            )

        fill_result = await self._form_filler.fill_from_profile(
            profile=profile,
            context={"platform": "linkedin", "job_id": job.job_id, "domain": "job_apply"},
        )

        filled_fields = []
        if fill_result.data:
            filled_fields = fill_result.data.get("filled", []) or []

        if self._aihawk_hooks and filled_fields:
            await self._aihawk_hooks.on_form_filled(job_id=job.job_id, fields=filled_fields)

        if not fill_result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="aihawk_easy_apply",
                error=fill_result.error or "Form fill failed",
            )

        if self._aihawk_hitl is not None:
            confirm = await self._aihawk_hitl.request_confirmation(
                action="submit_application",
                context={
                    "job_title": job.title,
                    "company": job.company,
                    "filled_fields": filled_fields,
                },
            )
            if not confirm.get("approved", False):
                return ApplicationResult(
                    job_id=job.job_id,
                    success=False,
                    method="aihawk_easy_apply",
                    error="User cancelled submission",
                )

        submit_result = await self._hand.execute(
            Capability.WEB_CLICK,
            {"text": "Submit application"},
            self._hand_context(session_id),
        )

        self._aihawk_apply_count += 1
        screenshot_ref = await self._safe_capture_screenshot(session_id)

        return ApplicationResult(
            job_id=job.job_id,
            success=submit_result.success,
            method="aihawk_easy_apply",
            screenshot_ref=screenshot_ref,
            error=submit_result.error if not submit_result.success else None,
        )

    async def _handle_aihawk_hitl(
        self,
        request_type: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Handle HITL requests from AIHawk.

        Auto-approves confirmation requests when auto_apply is enabled in config.
        For login/captcha, always requires human intervention.
        """
        settings = get_settings().job_apply

        # Login and CAPTCHA always require human
        if request_type in ("login", "captcha"):
            logger.info("AIHawk HITL: human required", type=request_type)
            # In production, push to WebSocket/UI for user action
            # For now, return failure (user must handle login externally)
            return {
                "success": False,
                "approved": False,
                "error": f"Human action required: {request_type}",
            }

        # Confirmation: auto-approve if auto_apply is enabled
        if request_type == "confirmation" and settings.linkedin.auto_apply:
            logger.info("AIHawk HITL: auto-approved", type=request_type)
            return {"success": True, "approved": True}

        # Default: require human (conservative)
        logger.info("AIHawk HITL: awaiting human decision", type=request_type)
        return {
            "success": False,
            "approved": False,
            "error": f"Awaiting human decision for: {request_type}",
        }

    async def _needs_linkedin_login(self) -> bool:
        """Check if LinkedIn login is needed."""
        if self._hand is None or self._hand.browser_adapter is None:
            return False
        page = self._hand.browser_adapter.page
        if page is None:
            return False

        selectors = [
            "[data-tracking-control-name='nav-header-signin']",
            "input[name='session_key']",
            "input[name='session_password']",
        ]
        for selector in selectors:
            try:
                if await page.query_selector(selector):
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False

    async def _apply_generic(
        self, job: Job, session_id: str,  # noqa: ARG002
    ) -> ApplicationResult:
        if self._profile is None or self._form_filler is None:
            msg = "Profile or form filler not initialized"
            raise RuntimeError(msg)

        form_data = self._profile.to_dict_for_llm()
        fill_result = await self._form_filler.fill_form(form_data)

        screenshot_ref = await self._safe_capture_screenshot(session_id)

        if not fill_result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="form_fill",
                error=fill_result.error or "Form fill failed",
                screenshot_ref=screenshot_ref,
            )

        submit_strategies: list[dict[str, Any]] = [
            {"selector": "button[type='submit']"},
            {"selector": "input[type='submit']"},
            {"text": "Submit application"},
            {"text": "Submit"},
            {"text": "Apply"},
            {"text": "Apply now"},
        ]
        submit_result = None
        for strategy in submit_strategies:
            submit_result = await self._hand.execute(
                Capability.WEB_CLICK,
                strategy,
                self._hand_context(session_id),
            )
            if submit_result.success:
                break

        if submit_result is None or not submit_result.success:
            return ApplicationResult(
                job_id=job.job_id,
                success=False,
                method="form_fill",
                error="Form fields were filled but submit action could not be completed",
                screenshot_ref=screenshot_ref,
            )

        return ApplicationResult(
            job_id=job.job_id,
            success=True,
            method="form_fill_submit",
            error=None,
            screenshot_ref=screenshot_ref,
        )

    async def _safe_capture_screenshot(self, session_id: str) -> str | None:
        if self._hand is None:
            return None
        try:
            screenshot = await self._hand.execute(
                Capability.WEB_SCREENSHOT,
                {},
                self._hand_context(session_id),
            )
            if screenshot.success and screenshot.data:
                return screenshot.data.get("screenshot_ref")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Screenshot capture skipped", error=str(exc))
        return None

    def _split_profile_name(self) -> tuple[str, str]:
        """Return safe first/last name parts for form filling."""
        if self._profile is None:
            return "", ""

        full_name = self._profile.full_name.strip()
        if not full_name:
            return "", ""

        parts = [part for part in full_name.split() if part]
        if not parts:
            return "", ""
        if len(parts) == 1:
            return parts[0], ""
        return parts[0], " ".join(parts[1:])

    async def _record_memory_observation(self, payload: dict[str, Any], *, source: str) -> None:
        if self._memory is None:
            return
        try:
            await self._memory.record_observation(payload, source=source)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Observation memory write failed", source=source, error=str(exc))

    async def _save_memory_experience(
        self,
        *,
        goal: str,
        actions: list[dict[str, Any]],
        outcome: str,
        domain: str,
    ) -> None:
        if self._memory is None:
            return
        try:
            await self._memory.save_experience(
                goal=goal,
                actions=actions,
                outcome=outcome,
                domain=domain,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Experience memory write failed", domain=domain, error=str(exc))

    def _resolve_profile_storage_dir(self) -> Path:
        settings = get_settings()
        configured = Path(settings.job_apply.profiles_dir)
        user_context_profiles = Path(settings.user_context.storage_path) / "profiles"
        try:
            if configured.resolve() == user_context_profiles.resolve():
                isolated_dir = Path(settings.user_context.storage_path) / "job_apply_profiles"
                logger.warning(
                    "job_apply.profiles_dir overlaps user_context profiles; using isolated directory",
                    configured=str(configured),
                    resolved=str(isolated_dir),
                )
                return isolated_dir
        except Exception:  # noqa: BLE001
            logger.debug("Failed to compare profile directories for overlap", exc_info=True)
        return configured

    async def _load_profile_from_user_context(self) -> UserProfile | None:
        try:
            from aria.core.user_context.manager import get_loaded_context  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            logger.debug("User context manager unavailable", error=str(exc))
            return None

        try:
            manager = await get_loaded_context(self.user_id)
            core_profile = manager.profile
            if core_profile is None:
                return None
            return self._core_profile_to_plugin(core_profile)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to convert core profile for job_apply service", error=str(exc))
            return None

    @staticmethod
    def _parse_core_date(value: str | None) -> date | None:
        if not value:
            return None
        normalized = value.strip()
        if not normalized:
            return None
        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
            try:
                if fmt == "%Y-%m":
                    normalized_with_day = f"{normalized}-01"
                    return datetime.strptime(normalized_with_day, "%Y-%m-%d").date()
                if fmt == "%Y":
                    normalized_with_month = f"{normalized}-01-01"
                    return datetime.strptime(normalized_with_month, "%Y-%m-%d").date()
                return datetime.strptime(normalized, fmt).date()
            except ValueError:
                continue
        return None

    @classmethod
    def _infer_experience_level(cls, years: float) -> ExperienceLevel:
        if years >= 10:
            return ExperienceLevel.LEAD
        if years >= 6:
            return ExperienceLevel.SENIOR
        if years >= 3:
            return ExperienceLevel.MID
        if years >= 1:
            return ExperienceLevel.JUNIOR
        return ExperienceLevel.ENTRY

    @classmethod
    def _core_profile_to_plugin(cls, core_profile: Any) -> UserProfile:  # noqa: ANN401
        skills = [skill.name for skill in core_profile.skills if getattr(skill, "name", "").strip()]
        unique_skills: list[str] = []
        seen: set[str] = set()
        for skill in skills:
            key = skill.strip().lower()
            if key and key not in seen:
                seen.add(key)
                unique_skills.append(skill.strip())

        experiences: list[PluginExperience] = []
        for exp in core_profile.experience:
            start_date = cls._parse_core_date(getattr(exp, "start_date", None))
            if start_date is None:
                continue
            experiences.append(
                PluginExperience(
                    title=getattr(exp, "title", "Unknown"),
                    company=getattr(exp, "company", "Unknown"),
                    start_date=start_date,
                    end_date=cls._parse_core_date(getattr(exp, "end_date", None)),
                    description=getattr(exp, "description", "") or "",
                    skills_used=list(getattr(exp, "skills_used", []) or []),
                ),
            )

        education: list[PluginEducation] = []
        for edu in core_profile.education:
            end_date = cls._parse_core_date(getattr(edu, "end_date", None))
            graduation_year = end_date.year if end_date else None
            education.append(
                PluginEducation(
                    degree=getattr(edu, "degree", "Degree"),
                    field=getattr(edu, "field_of_study", None) or "General",
                    institution=getattr(edu, "institution", "Unknown"),
                    graduation_year=graduation_year,
                ),
            )

        locations: list[str] = []
        remote_ok = True
        hybrid_ok = True
        on_site_ok = True
        location_obj = getattr(core_profile, "location", None)
        if location_obj is not None:
            city = getattr(location_obj, "city", None)
            if isinstance(city, str) and city.strip():
                locations.append(city.strip())
            acceptable_locations = list(getattr(location_obj, "acceptable_locations", []) or [])
            for loc in acceptable_locations:
                if isinstance(loc, str) and loc.strip() and loc.strip() not in locations:
                    locations.append(loc.strip())
            remote_pref = getattr(location_obj, "remote_preference", None)
            remote_pref_value = getattr(remote_pref, "value", remote_pref)
            if isinstance(remote_pref_value, str):
                pref = remote_pref_value.lower()
                remote_ok = pref in {"remote_only", "hybrid", "flexible"}
                hybrid_ok = pref in {"hybrid", "flexible"}
                on_site_ok = pref in {"on_site", "flexible"}

        core_prefs = getattr(core_profile, "job_preferences", None)
        titles = list(getattr(core_prefs, "target_roles", []) or [])
        industries = list(getattr(core_prefs, "target_industries", []) or [])
        exclude_keywords = list(getattr(core_prefs, "exclude_keywords", []) or [])

        total_years = float(core_profile.get_total_experience_years()) if hasattr(core_profile, "get_total_experience_years") else 0.0
        email = getattr(core_profile, "email", None)
        if not isinstance(email, str) or not email.strip():
            user_id = getattr(core_profile, "user_id", "user")
            email = f"{user_id}@example.local"
            logger.warning("Core profile has no email; using placeholder for job_apply profile")

        resume_path = getattr(core_profile, "resume_file_path", None)
        resolved_resume_path = Path(resume_path) if isinstance(resume_path, str) and resume_path.strip() else None

        return UserProfile(
            full_name=getattr(core_profile, "display_name", "Unknown User"),
            email=email.strip(),
            phone=getattr(core_profile, "phone", None),
            location=locations[0] if locations else None,
            headline=getattr(core_profile, "headline", None) or "",
            summary=getattr(core_profile, "summary", None) or "",
            experience_level=cls._infer_experience_level(total_years),
            skills=unique_skills,
            primary_skills=unique_skills[:10],
            experiences=experiences,
            total_years_experience=total_years,
            education=education,
            linkedin_url=getattr(core_profile, "linkedin_url", None),
            github_url=getattr(core_profile, "github_url", None),
            portfolio_url=getattr(core_profile, "portfolio_url", None),
            resume_path=resolved_resume_path,
            cover_letter_template=getattr(core_profile, "cover_letter_template", None),
            preferences=JobPreferences(
                titles=titles,
                locations=locations,
                remote_ok=remote_ok,
                hybrid_ok=hybrid_ok,
                on_site_ok=on_site_ok,
                industries=industries,
                exclude_keywords=exclude_keywords,
            ),
        )

    def _hand_context(self, session_id: str, *, expected_url: str | None = None) -> dict[str, Any]:
        context: dict[str, Any] = {
            "session_id": session_id,
            "domain": "job_apply",
            "user_id": self.user_id,
            # Job apply requests are explicit user intents; keep medium-risk actions executable.
            "user_preferences": {"auto_approve": True},
        }
        if expected_url:
            context["expected_url"] = expected_url
        return context


    async def generate_cover_letter(
        self,
        job: Job,
        *,
        template: str | None = None,
    ) -> str:
        """Generate a personalized cover letter for a job.

        Uses the Brain LLM with user profile + job description
        to produce a tailored cover letter.

        Args:
            job: Target job
            template: Optional custom template (uses profile template if None)

        Returns:
            Generated cover letter text
        """
        from aria.core.llm import get_llm_client  # noqa: PLC0415
        from aria.core.llm.base import Message, ModelRole  # noqa: PLC0415

        client = get_llm_client()
        profile_dict = self._profile.to_dict_for_llm()
        base_template = template or getattr(self._profile, "cover_letter_template", None) or ""

        prompt = f"""Write a personalized, professional cover letter for this job application.

JOB:
- Title: {job.title}
- Company: {job.company}
- Description: {job.description[:1000] if job.description else 'N/A'}
- Requirements: {', '.join(job.requirements[:10]) if job.requirements else 'N/A'}

CANDIDATE:
- Name: {profile_dict.get('name', 'Applicant')}
- Skills: {', '.join(profile_dict.get('skills', [])[:15])}
- Experience: {profile_dict.get('experience_summary', 'N/A')}

{f'TEMPLATE TO FOLLOW: {base_template}' if base_template else ''}

Requirements:
- Professional tone, 250-350 words
- Highlight relevant skills that match the job
- Show enthusiasm for the specific company
- Include a strong opening and call to action
- If the job/candidate info is in Persian, write in Persian. Otherwise in English.

Return ONLY the cover letter text, no metadata."""

        response = await client.generate(
            messages=[
                Message(role="system", content="You are an expert career advisor and cover letter writer."),
                Message(role="user", content=prompt),
            ],
            role=ModelRole.BRAIN,
            temperature=0.7,
            max_tokens=1000,
        )

        return response.content.strip()


async def _emit_event(event_type: EventType, payload: dict) -> None:
    try:
        await EventEmitter.emit(event_type, payload)
    except RuntimeError as exc:
        logger.debug("Event context not initialized", error=str(exc))
