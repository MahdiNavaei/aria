"""Independent zero-trust verification for Phase-07 Scenario-01 (Indeed)."""

from __future__ import annotations

import argparse
import json
import random
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup


REQUIRED_COLUMNS = [
    "Job Title",
    "Job Description (JD)",
    "Company Name",
    "Apply Link",
]


def _desktop() -> Path:
    import os

    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"


def _normalize_text(text: Any) -> str:
    value = str(text or "")
    value = re.sub(r"\s+", " ", value).strip().lower()
    return value


def _contains_loose(haystack: str, needle: str) -> bool:
    h = _normalize_text(haystack)
    n = _normalize_text(needle)
    if not n:
        return False
    if n in h:
        return True
    # Fallback: token overlap threshold for long strings
    n_tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", n) if len(t) >= 3]
    if not n_tokens:
        return False
    matched = sum(1 for t in n_tokens if t in h)
    return (matched / max(len(n_tokens), 1)) >= 0.5


def _http_get(url: str, timeout: int = 20) -> dict[str, Any]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,de;q=0.8",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }
    session = requests.Session()
    resp = session.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    return {
        "url_requested": url,
        "url_final": resp.url,
        "status_code": resp.status_code,
        "headers": {
            "content_type": resp.headers.get("content-type"),
            "server": resp.headers.get("server"),
        },
        "text": resp.text,
    }


def _extract_page_signals(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html or "", "html.parser")
    title = (soup.title.string if soup.title and soup.title.string else "").strip()
    h1 = ""
    for sel in ("h1", "[data-testid='jobsearch-JobInfoHeader-title']", "[data-testid='jobTitle']"):
        node = soup.select_one(sel)
        if node and node.get_text(strip=True):
            h1 = node.get_text(" ", strip=True)
            break
    company_candidates = []
    for sel in (
        "[data-testid='inlineHeader-companyName']",
        "[data-testid='companyName']",
        ".jobsearch-InlineCompanyRating div",
        ".companyName",
        "meta[property='og:site_name']",
    ):
        for node in soup.select(sel):
            if node.name == "meta":
                content = str(node.get("content") or "").strip()
                if content:
                    company_candidates.append(content)
            else:
                text = node.get_text(" ", strip=True)
                if text:
                    company_candidates.append(text)
    body_text = soup.get_text(" ", strip=True)
    return {
        "title": title,
        "h1": h1,
        "company_candidates": company_candidates[:10],
        "body_excerpt": body_text[:2000],
    }


@dataclass
class LinkVerification:
    row_index: int
    apply_link: str
    job_title_excel: str
    company_name_excel: str
    status_code: int | None
    final_url: str | None
    title_match: bool = False
    company_match: bool = False
    blocked: bool = False
    error: str | None = None
    page_signals: dict[str, Any] = field(default_factory=dict)


def _pick_rows(df: pd.DataFrame) -> list[int]:
    indices = list(df.index)
    if not indices:
        return []
    if len(indices) == 1:
        return [indices[0]]
    # deterministic sample
    random.seed(701)
    picks = random.sample(indices, 2) if len(indices) >= 2 else indices
    return sorted(picks)


def _verify_links(df: pd.DataFrame) -> list[LinkVerification]:
    results: list[LinkVerification] = []
    for idx in _pick_rows(df):
        row = df.loc[idx]
        url = str(row.get("Apply Link") or "").strip()
        title_excel = str(row.get("Job Title") or "").strip()
        company_excel = str(row.get("Company Name") or "").strip()
        item = LinkVerification(
            row_index=int(idx),
            apply_link=url,
            job_title_excel=title_excel,
            company_name_excel=company_excel,
            status_code=None,
            final_url=None,
        )
        if not url:
            item.error = "empty_apply_link"
            results.append(item)
            continue
        try:
            response = _http_get(url)
            item.status_code = int(response["status_code"])
            item.final_url = str(response["url_final"])
            item.blocked = item.status_code in {401, 403, 429}
            if item.status_code == 200:
                signals = _extract_page_signals(str(response["text"]))
                item.page_signals = {
                    "title": signals["title"],
                    "h1": signals["h1"],
                    "company_candidates": signals["company_candidates"],
                }
                search_blob = " | ".join(
                    [signals["title"], signals["h1"], *signals["company_candidates"], signals["body_excerpt"]],
                )
                item.title_match = _contains_loose(search_blob, title_excel)
                item.company_match = _contains_loose(search_blob, company_excel)
        except Exception as exc:  # noqa: BLE001
            item.error = str(exc)
        results.append(item)
    return results


def _verify_screenshot(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": str(path),
        "exists": path.exists(),
        "visual_proof_verified": False,
        "ocr_attempted": False,
        "ocr_available": False,
    }
    if not path.exists():
        result["error"] = "missing_file"
        return result
    try:
        from PIL import Image

        with Image.open(path) as img:
            result["format"] = img.format
            result["size"] = {"width": img.width, "height": img.height}
    except Exception as exc:  # noqa: BLE001
        result["image_parse_error"] = str(exc)

    try:
        import pytesseract  # type: ignore
        from PIL import Image

        result["ocr_available"] = True
        result["ocr_attempted"] = True
        text = pytesseract.image_to_string(Image.open(path))
        norm = _normalize_text(text)
        result["ocr_excerpt"] = text[:500]
        proof_terms = ["submitted", "application submitted", "thank you for applying", "bewerbung", "application"]
        result["visual_proof_verified"] = any(_normalize_text(term) in norm for term in proof_terms)
    except Exception as exc:  # noqa: BLE001
        result["ocr_error"] = str(exc)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Phase-07 Scenario-01 (Indeed) artifacts.")
    desktop = _desktop()
    parser.add_argument("--jobs-xlsx", default=str(desktop / "Jobs.xlsx"))
    parser.add_argument("--screenshot", default=str(desktop / "Indeed_Application_Success.png"))
    parser.add_argument(
        "--out-json",
        default=str(
            Path("Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/scenario-01-indeed")
            / "verify_scenario1_result.json"
        ),
    )
    args = parser.parse_args()

    jobs_path = Path(args.jobs_xlsx)
    screenshot_path = Path(args.screenshot)
    out_path = Path(args.out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    verification: dict[str, Any] = {
        "scenario": "phase7_scenario1_indeed",
        "jobs_xlsx": str(jobs_path),
        "screenshot": str(screenshot_path),
        "checks": {},
        "link_verification": [],
        "verdict": "FAIL",
    }

    if not jobs_path.exists():
        verification["checks"]["jobs_file_exists"] = False
        verification["error"] = "Jobs.xlsx not found"
        out_path.write_text(json.dumps(verification, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(verification, indent=2, ensure_ascii=True))
        return 1

    try:
        df = pd.read_excel(jobs_path)
        df = df.fillna("")
    except Exception as exc:  # noqa: BLE001
        verification["checks"]["jobs_file_readable"] = False
        verification["error"] = f"read_excel_failed:{exc}"
        out_path.write_text(json.dumps(verification, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(verification, indent=2, ensure_ascii=True))
        return 1

    cols = [str(c) for c in df.columns.tolist()]
    verification["checks"]["jobs_file_exists"] = True
    verification["checks"]["jobs_file_readable"] = True
    verification["checks"]["required_columns_exact"] = cols == REQUIRED_COLUMNS
    verification["checks"]["required_columns_present"] = all(c in cols for c in REQUIRED_COLUMNS)
    verification["checks"]["exactly_10_rows"] = int(len(df)) == 10
    verification["jobs_stats"] = {
        "row_count": int(len(df)),
        "columns": cols,
    }

    if verification["checks"]["required_columns_present"]:
        subset = df[REQUIRED_COLUMNS].copy()
        link_results = _verify_links(subset)
        verification["link_verification"] = [asdict(item) for item in link_results]
        verification["checks"]["sampled_links_count"] = len(link_results)
        verification["checks"]["sampled_links_http_200"] = sum(1 for x in link_results if x.status_code == 200)
        verification["checks"]["sampled_links_blocked"] = sum(1 for x in link_results if x.blocked)
        verification["checks"]["sampled_links_title_match"] = sum(1 for x in link_results if x.title_match)
        verification["checks"]["sampled_links_company_match"] = sum(1 for x in link_results if x.company_match)
    else:
        verification["checks"]["sampled_links_count"] = 0

    screenshot_result = _verify_screenshot(screenshot_path)
    verification["screenshot_verification"] = screenshot_result
    verification["checks"]["success_screenshot_exists"] = bool(screenshot_result.get("exists"))
    verification["checks"]["success_screenshot_visual_proof"] = bool(screenshot_result.get("visual_proof_verified"))

    # Strict verdict: all mandatory checks + at least one successful live link match for both company/title.
    live_links_ok = (
        verification["checks"].get("sampled_links_http_200", 0) >= 1
        and verification["checks"].get("sampled_links_title_match", 0) >= 1
        and verification["checks"].get("sampled_links_company_match", 0) >= 1
    )
    mandatory_ok = (
        verification["checks"]["jobs_file_exists"]
        and verification["checks"]["jobs_file_readable"]
        and verification["checks"]["required_columns_exact"]
        and verification["checks"]["exactly_10_rows"]
        and verification["checks"]["success_screenshot_exists"]
        and verification["checks"]["success_screenshot_visual_proof"]
    )
    verification["checks"]["live_link_crosscheck_ok"] = bool(live_links_ok)
    verification["verdict"] = "PASS" if (mandatory_ok and live_links_ok) else "FAIL"

    out_path.write_text(json.dumps(verification, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(verification, indent=2, ensure_ascii=True))
    return 0 if verification["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
