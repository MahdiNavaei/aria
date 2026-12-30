"""Privacy-safe public evidence for the resume-to-application QA scenario."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping


def _metrics(section: object, keys: tuple[str, ...]) -> dict[str, int | bool]:
    if not isinstance(section, Mapping):
        return {}
    result: dict[str, int | bool] = {}
    for key in keys:
        value = section.get(key)
        if isinstance(value, bool) or (isinstance(value, int) and value >= 0):
            result[key] = value
    return result


def public_resume_scenario_report(report: Mapping[str, Any]) -> dict[str, Any]:
    """Keep verified stage counts and outcomes; omit identity and free-form traces.

    This is an evidence projection, not a reconstruction of omitted fields. The
    caller's in-memory state is unchanged. Raw profiles, local paths, URLs,
    exception messages, application details, and screenshots stay out of public
    report files and stdout.
    """
    parsed = report.get("parse")
    data: dict[str, Any] = dict(_metrics(parsed, ("skills_count", "experience_count", "education_count")))
    checks = _metrics(
        parsed.get("checks") if isinstance(parsed, Mapping) else None,
        ("has_name_in_source", "has_email_in_source", "has_phone_in_source", "has_linkedin_in_source", "quality_ok"),
    )
    if checks:
        data["checks"] = checks
    result: dict[str, Any] = {
        "schema": "aria.qa.resume_scenario.public.v1",
        "evidence_scope": "privacy-safe stage counts and outcomes; source identity and free-form traces withheld",
        "parse": data,
        "search": _metrics(report.get("search"), ("total_results", "non_linkedin_results")),
        "matching": _metrics(report.get("matching"), ("processed_jobs", "matched_jobs")),
        "apply": _metrics(report.get("apply"), ("attempted", "successful")),
        "passed": report.get("passed") is True,
        "error_present": bool(report.get("error") or report.get("error_present")),
    }
    timestamp = report.get("generated_at")
    if isinstance(timestamp, str):
        try:
            # Permit only an actual timestamp, never arbitrary user text.
            result["generated_at"] = datetime.fromisoformat(timestamp).isoformat()
        except ValueError:
            pass
    return result
