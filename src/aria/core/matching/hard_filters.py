"""Hard filters for ARIA matching."""

from __future__ import annotations

from aria.config import get_settings
from aria.core.matching.schema import HardFilterResult, HardFiltersResult, JDExtraction
from aria.core.user_context.schema import UserProfile


class HardFilterChecker:
    """Run pass/fail checks before scoring."""

    def __init__(self, profile: UserProfile) -> None:
        self.profile = profile
        self.location = profile.location
        self.job_prefs = profile.job_preferences
        self.config = get_settings().matching.hard_filters

    def check_all(self, jd: JDExtraction) -> HardFiltersResult:
        results: list[HardFilterResult] = []
        results.append(self._maybe_run(self.config.check_location, self.check_location, "location", jd))
        results.append(self._maybe_run(self.config.check_visa, self.check_visa, "visa", jd))
        results.append(self._maybe_run(self.config.check_seniority, self.check_seniority, "seniority", jd))
        results.append(self._maybe_run(self.config.check_must_have_skills, self.check_must_have_skills, "must_have_skills", jd))
        results.append(self._maybe_run(self.config.check_exclude_keywords, self.check_exclude_keywords, "exclude_keywords", jd))
        failed = [r.filter_name for r in results if not r.passed]
        return HardFiltersResult(
            all_passed=len(failed) == 0,
            results=results,
            failed_filters=failed,
        )

    @staticmethod
    def _maybe_run(enabled: bool, func, name: str, jd: JDExtraction) -> HardFilterResult:
        if not enabled:
            return HardFilterResult(filter_name=name, passed=True, reason="Disabled by config")
        return func(jd)

    def check_location(self, jd: JDExtraction) -> HardFilterResult:
        if jd.remote:
            return HardFilterResult(filter_name="location", passed=True, reason="Job is remote")

        if not self.location:
            return HardFilterResult(filter_name="location", passed=True, reason="No location preference set")

        if self.location.remote_preference.value == "remote_only" and not jd.remote:
            return HardFilterResult(
                filter_name="location",
                passed=False,
                reason=f"Requires remote but job is in {jd.location}",
            )

        acceptable = self.location.acceptable_locations
        if not acceptable:
            return HardFilterResult(filter_name="location", passed=True, reason="No location restrictions")

        job_location = (jd.location or "").lower()
        for loc in acceptable:
            if loc.lower() in job_location or job_location in loc.lower():
                return HardFilterResult(filter_name="location", passed=True, reason=f"Location matches: {loc}")

        if self.location.willing_to_relocate:
            return HardFilterResult(filter_name="location", passed=True, reason="Willing to relocate")

        return HardFilterResult(
            filter_name="location",
            passed=False,
            reason=f"Job location ({jd.location}) not in acceptable locations",
        )

    def check_visa(self, jd: JDExtraction) -> HardFilterResult:
        if not self.job_prefs:
            return HardFilterResult(filter_name="visa", passed=True, reason="No visa preference set")

        if jd.requires_sponsorship is False and self.job_prefs.needs_sponsorship:
            return HardFilterResult(
                filter_name="visa",
                passed=False,
                reason="Job does not provide sponsorship but candidate requires it",
            )

        return HardFilterResult(filter_name="visa", passed=True, reason="Visa requirement compatible")

    def check_seniority(self, jd: JDExtraction) -> HardFilterResult:
        if not jd.seniority:
            return HardFilterResult(filter_name="seniority", passed=True, reason="No seniority specified in job")

        if not self.job_prefs or not self.job_prefs.seniority_levels:
            return HardFilterResult(filter_name="seniority", passed=True, reason="No seniority preference set")

        job_level = jd.seniority.lower()
        acceptable = [s.lower() for s in self.job_prefs.seniority_levels]
        if job_level in acceptable:
            return HardFilterResult(filter_name="seniority", passed=True, reason=f"Seniority matches: {job_level}")

        return HardFilterResult(
            filter_name="seniority",
            passed=False,
            reason=f"Job seniority ({jd.seniority}) not in preferred levels",
        )

    def check_must_have_skills(self, jd: JDExtraction) -> HardFilterResult:
        if not jd.required_skills:
            return HardFilterResult(
                filter_name="must_have_skills",
                passed=True,
                reason="No required skills specified",
            )

        candidate_skills = {s.name.lower() for s in self.profile.skills}
        required = {s.lower() for s in jd.required_skills[:5]}

        matched = required & candidate_skills
        match_ratio = len(matched) / len(required) if required else 1.0

        if match_ratio >= 0.6:
            return HardFilterResult(
                filter_name="must_have_skills",
                passed=True,
                reason=f"Has {len(matched)}/{len(required)} critical skills",
                details={"matched": list(matched), "required": list(required)},
            )

        missing = required - matched
        return HardFilterResult(
            filter_name="must_have_skills",
            passed=False,
            reason=f"Missing critical skills: {', '.join(sorted(missing))}",
            details={"missing": list(missing)},
        )

    def check_exclude_keywords(self, jd: JDExtraction) -> HardFilterResult:
        if not self.job_prefs or not self.job_prefs.exclude_keywords:
            return HardFilterResult(
                filter_name="exclude_keywords",
                passed=True,
                reason="No exclude keywords set",
            )

        text_to_check = f"{jd.title} {jd.description_text or ''}".lower()
        for keyword in self.job_prefs.exclude_keywords:
            if keyword.lower() in text_to_check:
                return HardFilterResult(
                    filter_name="exclude_keywords",
                    passed=False,
                    reason=f"Contains excluded keyword: {keyword}",
                )

        return HardFilterResult(filter_name="exclude_keywords", passed=True, reason="No excluded keywords found")


def check_hard_filters(profile: UserProfile, jd: JDExtraction) -> HardFiltersResult:
    """Convenience function to check all hard filters."""
    return HardFilterChecker(profile).check_all(jd)
