"""Phase-07 Scenario-01 (Indeed) ARIA execution harness.

Runs a real ARIA-driven resume -> Germany Indeed job search/match/apply workflow,
then materializes Phase-07-required Desktop artifacts (`Jobs.xlsx`, success screenshot copy)
without fabricating data.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import shutil
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import openpyxl


def _find_repo_root(start: Path) -> Path:
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "src" / "aria").exists():
            return candidate
    raise RuntimeError("repo root not found from script path")


SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = _find_repo_root(SCRIPT_PATH)
SRC_ROOT = REPO_ROOT / "src"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from scripts.e2e.run_resume_germany_apply_scenario import (  # noqa: E402
    ScenarioReport,
    _configure_logging,
    run_scenario,
)

from aria.utils.qa_report import public_resume_scenario_report  # noqa: E402

LOGGER = logging.getLogger("phase7_s01_indeed")


REQUIRED_COLUMNS = [
    "Job Title",
    "Job Description (JD)",
    "Company Name",
    "Apply Link",
]


def _desktop() -> Path:
    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _write_jobs_excel(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    _ensure_parent(path)
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Jobs"
    sheet.append(REQUIRED_COLUMNS)

    written = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        desc = str(row.get("description") or "").strip()
        company = str(row.get("company") or "").strip()
        link = str(row.get("url") or "").strip()
        if not title or not link:
            continue
        sheet.append([title, desc, company, link])
        written += 1

    workbook.save(path)
    workbook.close()
    return {"path": str(path), "rows_written": written, "columns": REQUIRED_COLUMNS}


def _candidate_paths(ref: str, runtime_dir: Path) -> list[Path]:
    raw = str(ref or "").strip()
    if not raw:
        return []
    p = Path(raw)
    candidates: list[Path] = []
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.extend(
            [
                (runtime_dir / p),
                (REPO_ROOT / p),
                Path.cwd() / p,
            ],
        )
    # Also try stripping URI-ish prefix if present.
    if raw.startswith("file://"):
        candidates.append(Path(raw.replace("file://", "", 1)))
    seen: set[str] = set()
    unique: list[Path] = []
    for item in candidates:
        key = str(item)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _copy_success_screenshot(
    report: ScenarioReport,
    runtime_dir: Path,
    desktop_dir: Path,
) -> dict[str, Any]:
    apply_data = report.apply if isinstance(report.apply, dict) else {}
    success = apply_data.get("success") if isinstance(apply_data.get("success"), dict) else {}
    screenshot_ref = str(success.get("screenshot_ref") or "").strip()

    # Phase-07 requires a final success screenshot. We only copy if one exists.
    resolved: Path | None = None
    for candidate in _candidate_paths(screenshot_ref, runtime_dir):
        if candidate.exists() and candidate.is_file():
            resolved = candidate
            break

    if resolved is None:
        # Fallback scan for likely screenshots in runtime dir.
        for pattern in ("*.png", "*.jpg", "*.jpeg", "**/*.png", "**/*.jpg", "**/*.jpeg"):
            for candidate in runtime_dir.glob(pattern):
                if candidate.is_file():
                    resolved = candidate
                    break
            if resolved is not None:
                break

    if resolved is None:
        return {
            "copied": False,
            "reason": "screenshot_not_found",
            "screenshot_ref": screenshot_ref,
        }

    ext = resolved.suffix.lower() or ".png"
    target = desktop_dir / f"Indeed_Application_Success{ext}"
    shutil.copy2(resolved, target)
    return {
        "copied": True,
        "source": str(resolved),
        "target": str(target),
        "screenshot_ref": screenshot_ref,
    }


def _status_text(value: Any) -> str:
    return str(getattr(value, "value", value) or "").strip()


async def _run(args: argparse.Namespace) -> int:
    desktop_dir = _desktop()
    runtime_dir = Path(args.runtime_dir).resolve()
    runtime_dir.mkdir(parents=True, exist_ok=True)

    log_path = runtime_dir / "scenario1_indeed_aria_execution.log"
    _configure_logging(log_path)

    resume_path = Path(args.resume_path).resolve()
    if not resume_path.exists():
        payload = {
            "ok": False,
            "error": "resume_not_found",
            "runtime_dir": "[withheld: local path]",
        }
        (runtime_dir / "scenario1_manifest.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(json.dumps(payload, ensure_ascii=True))
        return 2

    start = datetime.now(UTC)
    LOGGER.info("Phase7 Scenario1 starting; input resume path withheld")

    report = await run_scenario(
        resume_path=resume_path,
        user_id=args.user_id,
        output_dir=runtime_dir,
    )

    end = datetime.now(UTC)

    report_json = public_resume_scenario_report(asdict(report))
    report_path = runtime_dir / "resume_germany_apply_scenario_report.json"
    report_path.write_text(json.dumps(report_json, indent=2, ensure_ascii=False), encoding="utf-8")

    search_rows = []
    if isinstance(report.search, dict):
        sample = report.search.get("sample")
        if isinstance(sample, list):
            search_rows = [item for item in sample if isinstance(item, dict)]

    jobs_excel_path = desktop_dir / "Jobs.xlsx"
    jobs_excel_meta = _write_jobs_excel(jobs_excel_path, search_rows)
    screenshot_meta = _copy_success_screenshot(report, runtime_dir, desktop_dir)

    manifest = {
        "scenario": "phase7_scenario1_indeed",
        "started_at": start.isoformat(),
        "finished_at": end.isoformat(),
        "duration_seconds": round((end - start).total_seconds(), 3),
        "repo_root": "[withheld: local path]",
        "runtime_dir": "[withheld: local path]",
        "resume_path": "[withheld: local path]",
        "desktop_jobs_excel": "[withheld: local path]",
        "jobs_excel_meta": {key: jobs_excel_meta[key] for key in ("rows_written", "columns")},
        "screenshot_meta": {"copied": bool(screenshot_meta.get("copied")),
                            "reason": "[withheld: diagnostic text]" if screenshot_meta.get("reason") else None},
        "aria_report_path": "[withheld: local path]",
        "aria_report_summary": {
            "passed": bool(report.passed),
            "error": "[withheld: diagnostic text]" if report.error else None,
            "parse_quality_ok": bool(
                isinstance(report.parse, dict)
                and isinstance(report.parse.get("checks"), dict)
                and report.parse["checks"].get("quality_ok")
            ),
            "search_non_linkedin_results": int(
                (report.search or {}).get("non_linkedin_results", 0) if isinstance(report.search, dict) else 0,
            ),
            "matched_jobs": int((report.matching or {}).get("matched_jobs", 0) if isinstance(report.matching, dict) else 0),
            "apply_successful": bool((report.apply or {}).get("successful") if isinstance(report.apply, dict) else False),
        },
        "env_snapshot": {
            "BROWSER_HEADLESS": os.getenv("BROWSER_HEADLESS"),
            "BROWSER_SLOW_MO": os.getenv("BROWSER_SLOW_MO"),
        },
    }
    manifest_path = runtime_dir / "scenario1_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    LOGGER.info(
        "Phase7 Scenario1 completed",
        extra={
            "aria_passed": report.passed,
            "jobs_rows": jobs_excel_meta["rows_written"],
            "apply_successful": manifest["aria_report_summary"]["apply_successful"],
            "screenshot_copied": screenshot_meta.get("copied"),
        },
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=True))

    # Phase-07 scenario is successful only if ARIA overall pass + exact 10 rows + success screenshot copied.
    exact_jobs = jobs_excel_meta.get("rows_written") == 10
    final_success = bool(report.passed) and exact_jobs and bool(screenshot_meta.get("copied"))
    return 0 if final_success else 1


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase-07 Scenario-01 (Indeed) via ARIA.")
    parser.add_argument(
        "--resume-path",
        required=True,
        help="Absolute path to the resume PDF required by the scenario.",
    )
    parser.add_argument(
        "--runtime-dir",
        default=str(REPO_ROOT / "docs" / "Persian" / "QA" / "report" / "Phase-07-RealWorld" / "artifacts" / "scenario-01-indeed" / "runtime"),
        help="Local directory for raw runtime logs; never publish raw logs or screenshots.",
    )
    parser.add_argument(
        "--user-id",
        default="phase7_indeed_audit",
        help="ARIA user_id used for this audit run.",
    )
    return parser.parse_args()


def main() -> int:
    return asyncio.run(_run(_parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())

