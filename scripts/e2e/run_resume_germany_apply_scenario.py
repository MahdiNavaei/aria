"""Headless Windows scenario: parse resume + Germany job search/match/apply."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from aria.adapters.browser.adapter import BrowserAdapter
from aria.core.hand.capability import Capability, ExecutionContext
from aria.core.llm import close_llm_client
from aria.core.user_context.manager import get_loaded_context
from aria.core.user_context.profile_builder import ProfileBuilder
from aria.plugins.job_apply.models.job import Job, JobStatus
from aria.plugins.job_apply.search import search_jobs
from aria.plugins.job_apply.service import JobApplyService
from aria.utils.qa_report import public_resume_scenario_report

LOGGER = logging.getLogger("resume_germany_apply")


@dataclass
class ScenarioReport:
    generated_at: str
    resume_path: str
    user_id: str
    parse: dict[str, Any] = field(default_factory=dict)
    search: dict[str, Any] = field(default_factory=dict)
    matching: dict[str, Any] = field(default_factory=dict)
    apply: dict[str, Any] = field(default_factory=dict)
    passed: bool = False
    error: str | None = None


def _configure_logging(log_path: Path) -> None:
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_path, encoding="utf-8"),
        ],
    )


def _normalize_search_term(headline: str | None, skills: list[str]) -> str:
    if headline:
        cleaned = headline.split("|", maxsplit=1)[0].strip()
        cleaned = re.sub(r"\bformer\b", "", cleaned, flags=re.IGNORECASE).strip(" -")
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        if cleaned:
            return cleaned
    if skills:
        return f"{skills[0]} Engineer"
    return "Machine Learning Engineer"


def _build_search_terms(headline: str | None, skills: list[str]) -> list[str]:
    candidate_terms = [
        _normalize_search_term(headline, skills),
        "Machine Learning Engineer",
        "AI Engineer",
        "MLOps Engineer",
        "Data Scientist",
        "LLM Engineer",
    ]
    if skills:
        candidate_terms.insert(1, f"{skills[0]} Engineer")
    if len(skills) >= 2:
        candidate_terms.insert(2, f"{skills[0]} {skills[1]} Engineer")

    deduped: list[str] = []
    seen: set[str] = set()
    for term in candidate_terms:
        normalized = re.sub(r"\s+", " ", term or "").strip()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            deduped.append(normalized)
    return deduped


def _normalize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized_rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        url = str(row.get("url") or "").strip()
        title = str(row.get("title") or "").strip()
        company = str(row.get("company") or "").strip()
        location = str(row.get("location") or "").strip()
        description = str(row.get("description") or "").strip()
        source = str(row.get("source") or "unknown").strip() or "unknown"

        if not url or not title:
            continue
        lower_url = url.lower()
        if "linkedin." in lower_url:
            continue
        if "#" == lower_url[-1:] or "jk=123456789abcdef0" in lower_url:
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)
        normalized_rows.append(
            {
                "title": title,
                "company": company,
                "location": location,
                "url": url,
                "description": description,
                "source": source,
            },
        )
    return normalized_rows


def _domain_from_url(url: str) -> str:
    match = re.search(r"https?://([^/]+)", url.lower())
    return match.group(1) if match else ""


async def _parse_resume_and_store(user_id: str, resume_path: Path) -> dict[str, Any]:
    builder = ProfileBuilder(user_id)
    profile = builder.from_resume(str(resume_path))
    raw_text = builder._extract_pdf(resume_path)

    manager = await get_loaded_context(user_id)
    await manager.set_profile(profile)

    has_name = bool(profile.display_name and profile.display_name.lower() in raw_text.lower())
    has_email = bool(profile.email and profile.email.lower() in raw_text.lower())
    has_phone = bool(profile.phone and re.sub(r"\s+", "", profile.phone) in re.sub(r"\s+", "", raw_text))
    has_linkedin = bool(profile.linkedin_url and "linkedin.com/in/" in raw_text.lower())
    quality_ok = (
        has_name
        and has_email
        and len(profile.skills) >= 10
        and len(profile.experience) >= 1
        and len(profile.education) >= 1
    )

    return {
        "profile_id": profile.profile_id,
        "display_name": profile.display_name,
        "headline": profile.headline,
        "email": profile.email,
        "phone": profile.phone,
        "linkedin_url": profile.linkedin_url,
        "skills_count": len(profile.skills),
        "experience_count": len(profile.experience),
        "education_count": len(profile.education),
        "top_skills": [skill.name for skill in profile.skills[:20]],
        "checks": {
            "has_name_in_source": has_name,
            "has_email_in_source": has_email,
            "has_phone_in_source": has_phone,
            "has_linkedin_in_source": has_linkedin,
            "quality_ok": quality_ok,
        },
    }


async def _search_germany_jobs(profile_data: dict[str, Any]) -> dict[str, Any]:
    search_terms = _build_search_terms(
        headline=profile_data.get("headline"),
        skills=profile_data.get("top_skills", []),
    )
    attempts: list[dict[str, Any]] = []
    for term in search_terms:
        response = await search_jobs(
            search_term=term,
            location="Germany",
            results_wanted=30,
            sites=["indeed"],
            country_indeed="germany",
        )
        jobs = response.get("jobs", []) if isinstance(response, dict) else []
        filtered = _normalize_rows([item for item in jobs if isinstance(item, dict)])
        attempt = {
            "term": term,
            "strategy": "jobspy",
            "total_results": len(jobs),
            "usable_results": len(filtered),
            "error": response.get("error") if isinstance(response, dict) else None,
        }
        attempts.append(attempt)
        if filtered:
            return {
                "search_term": term,
                "search_terms_tried": search_terms,
                "location": "Germany",
                "country_indeed": "germany",
                "total_results": len(jobs),
                "non_linkedin_results": len(filtered),
                "sample": filtered[:10],
                "error": None,
                "strategy": "jobspy",
                "attempts": attempts,
            }

    for term in search_terms:
        fallback_rows = await _search_with_browser_fallback(term, "Germany")
        filtered = _normalize_rows(fallback_rows)
        attempts.append(
            {
                "term": term,
                "strategy": "browser_fallback",
                "total_results": len(fallback_rows),
                "usable_results": len(filtered),
                "error": None,
            },
        )
        if filtered:
            return {
                "search_term": term,
                "search_terms_tried": search_terms,
                "location": "Germany",
                "country_indeed": "germany",
                "total_results": len(fallback_rows),
                "non_linkedin_results": len(filtered),
                "sample": filtered[:10],
                "error": None,
                "strategy": "browser_fallback",
                "attempts": attempts,
            }

    return {
        "search_term": search_terms[0] if search_terms else "Machine Learning Engineer",
        "search_terms_tried": search_terms,
        "location": "Germany",
        "country_indeed": "germany",
        "total_results": 0,
        "non_linkedin_results": 0,
        "sample": [],
        "error": "No usable non-linkedin jobs found across search strategies",
        "strategy": "none",
        "attempts": attempts,
    }


async def _search_with_browser_fallback(search_term: str, location: str) -> list[dict[str, Any]]:
    adapter = BrowserAdapter()
    context = ExecutionContext(session_id="resume-germany-search", domain="desktop")
    try:
        await adapter.initialize()
        from urllib.parse import quote_plus  # noqa: PLC0415

        query = quote_plus(search_term)
        loc = quote_plus(location)
        url = f"https://de.indeed.com/jobs?q={query}&l={loc}"
        nav_result = await adapter.execute(Capability.WEB_NAVIGATE, {"url": url}, context)
        if not nav_result.success:
            return []

        rows: list[dict[str, Any]] = []
        for _ in range(5):
            await adapter.execute(Capability.WEB_WAIT, {"timeout": 2500}, context)
            page = adapter.page
            if page is None:
                break
            collected = await page.evaluate(
                """
() => {
  const cards = Array.from(
    document.querySelectorAll(
      "a[href*='/rc/clk'], a[href*='/viewjob'], a[href*='/pagead/clk']"
    )
  );
  const out = [];
  for (const anchor of cards) {
    const href = anchor.href || "";
    if (!href) continue;
    const card = anchor.closest('div.job_seen_beacon, div.cardOutline, div[data-testid=\"slider_item\"], li, article, div') || anchor.parentElement;
    const title = (anchor.textContent || card?.querySelector('h2, h3, [data-testid=\"job-title\"]')?.textContent || '').trim();
    const company = (card?.querySelector('[data-testid=\"company-name\"], .companyName')?.textContent || '').trim();
    const loc = (card?.querySelector('[data-testid=\"text-location\"], .companyLocation')?.textContent || '').trim();
    const snippet = (card?.querySelector('[data-testid=\"job-snippet\"], .job-snippet')?.textContent || '').trim();
    if (!title) continue;
    out.push({ title, company, location: loc, url: href, description: snippet, source: 'indeed' });
  }
  return out;
}
                """,
            )
            if isinstance(collected, list):
                for item in collected:
                    if not isinstance(item, dict):
                        continue
                    row = {
                        "title": str(item.get("title") or "").strip(),
                        "company": str(item.get("company") or "").strip(),
                        "location": str(item.get("location") or "").strip(),
                        "url": str(item.get("url") or "").strip(),
                        "description": str(item.get("description") or "").strip(),
                        "source": "indeed",
                    }
                    if row["url"] and row["title"] and "linkedin." not in row["url"].lower():
                        rows.append(row)

            deduped: dict[str, dict[str, Any]] = {}
            for row in rows:
                key = row["url"]
                if key and key not in deduped:
                    deduped[key] = row
            rows = list(deduped.values())
            if len(rows) >= 10:
                break
            await adapter.execute(Capability.WEB_SCROLL, {"direction": "down", "amount": 1500}, context)
        return rows
    except Exception:  # noqa: BLE001
        LOGGER.exception("Browser fallback job search failed")
        return []
    finally:
        await adapter.cleanup()


async def _extract_match_apply(
    user_id: str,
    search_data: dict[str, Any],
    *,
    max_extract_attempts: int = 6,
    max_apply_attempts: int = 3,
) -> tuple[dict[str, Any], dict[str, Any]]:
    service = JobApplyService(user_id=user_id)
    await service.initialize()

    candidates = list(search_data.get("sample", []))
    processed_jobs: list[Job] = []
    extraction_logs: list[dict[str, Any]] = []
    for idx, candidate in enumerate(candidates[:max_extract_attempts], start=1):
        url = str(candidate.get("url", "")).strip()
        if not url:
            continue
        LOGGER.info("Extract/match candidate", extra={"index": idx, "url": url})
        job = await service.process_job_url(
            url=url,
            auto_apply=False,
            session_id=f"resume-germany-{idx}",
        )
        extraction_logs.append(
            {
                "url": url,
                "status": job.status.value if job else "extraction_failed",
                "match_score": job.match_score if job else None,
                "company": job.company if job else None,
                "title": job.title if job else None,
            },
        )
        if job is not None:
            processed_jobs.append(job)

    matched = [
        job for job in processed_jobs
        if job.status == JobStatus.MATCHED and (job.match_score or 0) >= 60
    ]
    matched.sort(key=lambda item: item.match_score or 0, reverse=True)

    matching_data = {
        "processed_jobs": len(processed_jobs),
        "matched_jobs": len(matched),
        "attempts": extraction_logs,
        "top_match": {
            "job_id": matched[0].job_id,
            "title": matched[0].title,
            "company": matched[0].company,
            "url": matched[0].url,
            "match_score": matched[0].match_score,
            "source_domain": _domain_from_url(matched[0].url),
        } if matched else None,
    }

    apply_attempts: list[dict[str, Any]] = []
    successful_apply: dict[str, Any] | None = None
    for idx, job in enumerate(matched[:max_apply_attempts], start=1):
        result = await service.apply_to_job(job, session_id=f"resume-germany-apply-{idx}")
        attempt = {
            "job_id": job.job_id,
            "title": job.title,
            "company": job.company,
            "url": job.url,
            "match_score": job.match_score,
            "success": result.success,
            "method": result.method,
            "error": result.error,
            "screenshot_ref": result.screenshot_ref,
        }
        apply_attempts.append(attempt)
        if result.success:
            successful_apply = attempt
            break

    apply_data = {
        "attempted": len(apply_attempts),
        "successful": successful_apply is not None,
        "success": successful_apply,
        "attempts": apply_attempts,
    }
    return matching_data, apply_data


async def run_scenario(resume_path: Path, user_id: str, output_dir: Path) -> ScenarioReport:
    report = ScenarioReport(
        generated_at=datetime.now(UTC).isoformat(),
        resume_path=str(resume_path),
        user_id=user_id,
    )
    try:
        parse_data = await _parse_resume_and_store(user_id, resume_path)
        report.parse = parse_data

        search_data = await _search_germany_jobs(parse_data)
        report.search = search_data
        if search_data.get("error"):
            report.error = f"search failed: {search_data['error']}"
            return report
        if search_data.get("non_linkedin_results", 0) == 0:
            report.error = "no non-linkedin Germany jobs were returned"
            return report

        matching_data, apply_data = await _extract_match_apply(user_id, search_data)
        report.matching = matching_data
        report.apply = apply_data

        report.passed = bool(
            parse_data.get("checks", {}).get("quality_ok")
            and search_data.get("non_linkedin_results", 0) > 0
            and matching_data.get("matched_jobs", 0) > 0
            and apply_data.get("successful")
        )
        if not report.passed and report.error is None:
            report.error = "one or more scenario checks failed"
        return report
    except Exception as exc:  # noqa: BLE001
        LOGGER.exception("Scenario failed")
        report.error = str(exc)
        return report
    finally:
        try:
            from aria.core.hand import get_hand  # noqa: PLC0415

            hand = await get_hand()
            await hand.cleanup()
        except Exception:  # noqa: BLE001
            LOGGER.debug("Hand cleanup failed", exc_info=True)
        await close_llm_client()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run resume parse + Germany non-LinkedIn apply scenario.")
    parser.add_argument(
        "--resume-path",
        required=True,
        help="Absolute path to resume file (PDF/DOCX/TXT).",
    )
    parser.add_argument(
        "--user-id",
        default="resume_germany_audit",
        help="User identifier used for context/profile storage.",
    )
    parser.add_argument(
        "--output-dir",
        default="reports/scenario_outputs",
        help="Folder for logs and JSON report.",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    log_path = output_dir / "resume_germany_apply_scenario.log"
    _configure_logging(log_path)

    resume_path = Path(args.resume_path).resolve()
    if not resume_path.exists():
        print(json.dumps({"passed": False, "error": "resume_not_found"}, ensure_ascii=False))
        return 1

    report = asyncio.run(run_scenario(resume_path, args.user_id, output_dir))
    report_path = output_dir / "resume_germany_apply_scenario_report.json"
    public_report = public_resume_scenario_report(asdict(report))
    report_path.write_text(json.dumps(public_report, indent=2, ensure_ascii=False), encoding="utf-8")

    LOGGER.info("Privacy-safe scenario report written; keep local diagnostic logs private")
    LOGGER.info("Scenario passed: %s", report.passed)
    print(json.dumps(public_report, indent=2, ensure_ascii=True))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
