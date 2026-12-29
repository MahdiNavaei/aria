"""Multi-platform job search using python-jobspy.

Searches LinkedIn, Indeed, Glassdoor, Google, and ZipRecruiter
simultaneously. Requires: pip install python-jobspy
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


async def search_jobs(
    search_term: str,
    location: str = "",
    results_wanted: int = 20,
    sites: list[str] | None = None,
    country_indeed: str | None = None,
) -> dict[str, Any]:
    """Search for jobs across multiple job boards.

    Args:
        search_term: Job title or keywords to search
        location: Location filter (city, state, "Remote", etc.)
        results_wanted: Maximum results to return
        sites: Job boards to search (default: linkedin, indeed, glassdoor)
        country_indeed: Indeed country code/name (inferred from location when omitted)

    Returns:
        Dict with "jobs" list and "metadata"
    """
    if not search_term:
        return {"error": "search_term is required", "jobs": []}

    site_list = sites or ["linkedin", "indeed", "glassdoor"]
    resolved_country = (country_indeed or _infer_country_indeed(location)).strip().lower() or "usa"

    try:
        rows = _scrape_jobspy_records(
            site_name=site_list,
            search_term=search_term,
            location=location or None,
            results_wanted=results_wanted,
            country_indeed=resolved_country,
        )

        jobs = []
        for row in rows:
            jobs.append({
                "title": str(row.get("title", "")),
                "company": str(row.get("company_name", "") or row.get("company", "")),
                "location": str(row.get("location", "")),
                "url": str(row.get("job_url", "") or row.get("link", "")),
                "source": str(row.get("site", "")),
                "date_posted": str(row.get("date_posted", "")),
                "description": str(row.get("description", ""))[:500],
                "salary": str(row.get("min_amount", "")) if row.get("min_amount") else None,
                "is_remote": bool(row.get("is_remote", False)),
            })

        logger.info(
            "Job search completed",
            search_term=search_term,
            results=len(jobs),
            sites=site_list,
        )

        return {
            "jobs": jobs,
            "metadata": {
                "search_term": search_term,
                "location": location,
                "sites": site_list,
                "country_indeed": resolved_country,
                "total_results": len(jobs),
            },
        }

    except Exception as exc:
        logger.error("Job search failed", error=str(exc))
        return {
            "error": str(exc),
            "jobs": [],
        }


def _infer_country_indeed(location: str) -> str:
    """Infer Indeed country from free-form location text."""
    normalized = (location or "").strip().lower()
    if not normalized:
        return "usa"

    germany_markers = {
        "germany",
        "deutschland",
        "berlin",
        "munich",
        "münchen",
        "hamburg",
        "frankfurt",
        "stuttgart",
        "dusseldorf",
        "düsseldorf",
        "cologne",
        "köln",
    }
    if any(marker in normalized for marker in germany_markers):
        return "germany"

    if any(marker in normalized for marker in {"uk", "united kingdom", "london"}):
        return "uk"

    if any(marker in normalized for marker in {"canada", "toronto", "vancouver"}):
        return "canada"

    return "usa"


def _scrape_jobspy_records(
    *,
    site_name: list[str],
    search_term: str,
    location: str | None,
    results_wanted: int,
    country_indeed: str,
) -> list[dict[str, Any]]:
    """Execute jobspy in a subprocess for Windows stability."""
    payload = {
        "site_name": site_name,
        "search_term": search_term,
        "location": location,
        "results_wanted": results_wanted,
        "country_indeed": country_indeed,
    }
    runner = (
        "import json,sys\n"
        "params=json.loads(sys.argv[1])\n"
        "try:\n"
        "    from jobspy import scrape_jobs\n"
        "except Exception as exc:\n"
        "    print(json.dumps({'__error__': f'python-jobspy import failed: {exc}'}))\n"
        "    raise SystemExit(0)\n"
        "df=scrape_jobs(**params)\n"
        "records=df.to_dict(orient='records')\n"
        "print(json.dumps(records, ensure_ascii=False))\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", runner, json.dumps(payload, ensure_ascii=False)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )
    stdout = completed.stdout.strip()
    stderr = completed.stderr.strip()
    if completed.returncode != 0:
        msg = stderr or stdout or f"jobspy subprocess failed with code {completed.returncode}"
        raise RuntimeError(msg)
    if not stdout:
        return []
    parsed = json.loads(stdout)
    if isinstance(parsed, dict) and "__error__" in parsed:
        raise RuntimeError(str(parsed["__error__"]))
    if not isinstance(parsed, list):
        raise RuntimeError("Unexpected jobspy subprocess payload")
    normalized: list[dict[str, Any]] = []
    for item in parsed:
        if isinstance(item, dict):
            normalized.append(item)
    return normalized
