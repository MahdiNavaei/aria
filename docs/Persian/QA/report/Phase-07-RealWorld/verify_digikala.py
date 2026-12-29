"""Independent zero-trust verification for Phase-07 Scenario-02 (Digikala)."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup
from docx import Document


SPEC_COLUMNS = [
    "Seller Name",
    "Has Discount?",
    "Discount Amount",
    "Original Price",
    "Final Price",
    "URL",
]


def _parse_int(value: Any) -> int | None:
    digits = re.sub(r"[^\d]", "", str(value or ""))
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:
        return None


def _norm(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def _read_excel(path: Path) -> tuple[pd.DataFrame | None, dict[str, Any]]:
    if not path.exists():
        return None, {"exists": False, "error": "missing_file"}
    try:
        df = pd.read_excel(path).fillna("")
    except Exception as exc:  # noqa: BLE001
        return None, {"exists": True, "readable": False, "error": str(exc)}
    stats = {
        "exists": True,
        "readable": True,
        "columns": [str(c) for c in df.columns.tolist()],
        "row_count": int(len(df)),
        "required_columns_exact": [str(c) for c in df.columns.tolist()] == SPEC_COLUMNS,
        "required_columns_present": all(c in df.columns for c in SPEC_COLUMNS),
    }
    return df, stats


def _read_docx_recommendation(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"path": str(path), "exists": path.exists(), "recommended_seller": "", "text_excerpt": ""}
    if not path.exists():
        result["error"] = "missing_file"
        return result
    try:
        doc = Document(path)
        lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        text = "\n".join(lines)
        result["text_excerpt"] = text[:4000]
        for line in lines:
            if line.lower().startswith("recommended seller:"):
                result["recommended_seller"] = line.split(":", 1)[1].strip()
                break
    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)
    return result


def _load_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _load_shadow_parse_from_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        return {}
    for key in ("shadow_detail", "shadow_search"):
        node = manifest.get(key)
        if not isinstance(node, dict):
            continue
        parse_obj = node.get("parse_summary")
        if isinstance(parse_obj, dict):
            return parse_obj
        html_path = str(node.get("html_path") or "")
        if html_path:
            html = Path(html_path)
            parse_path = html.with_suffix(".parse.json")
            data = _load_json(parse_path, {})
            if isinstance(data, dict):
                return data
    return {}


def _compare_shadow_vs_excel(df: pd.DataFrame, shadow_parse: dict[str, Any]) -> dict[str, Any]:
    excel_rows = []
    for _, row in df.iterrows():
        excel_rows.append(
            {
                "seller": str(row.get("Seller Name") or "").strip(),
                "final_price": _parse_int(row.get("Final Price")),
                "original_price": _parse_int(row.get("Original Price")),
                "url": str(row.get("URL") or "").strip(),
            }
        )
    excel_rows = [r for r in excel_rows if r["seller"]]
    shadow_rows_raw = shadow_parse.get("sellers", []) if isinstance(shadow_parse, dict) else []
    shadow_rows = []
    for row in shadow_rows_raw if isinstance(shadow_rows_raw, list) else []:
        if not isinstance(row, dict):
            continue
        shadow_rows.append(
            {
                "seller": str(row.get("seller_name") or "").strip(),
                "final_price": _parse_int(row.get("price_with_discount") or row.get("final_price")),
                "original_price": _parse_int(row.get("price_without_discount") or row.get("original_price")),
                "url": str(row.get("url") or "").strip(),
            }
        )
    shadow_rows = [r for r in shadow_rows if r["seller"]]
    shadow_map = { _norm(r["seller"]): r for r in shadow_rows }
    mismatches = []
    matches = 0
    matched_prices = 0
    for r in excel_rows:
        key = _norm(r["seller"])
        s = shadow_map.get(key)
        if not s:
            continue
        matches += 1
        price_ok = (
            (r["final_price"] is None or s["final_price"] is None or r["final_price"] == s["final_price"])
            and (r["original_price"] is None or s["original_price"] is None or r["original_price"] == s["original_price"])
        )
        if price_ok:
            matched_prices += 1
        else:
            mismatches.append(
                {
                    "seller": r["seller"],
                    "excel_final_price": r["final_price"],
                    "shadow_final_price": s["final_price"],
                    "excel_original_price": r["original_price"],
                    "shadow_original_price": s["original_price"],
                }
            )
    return {
        "excel_row_count": len(excel_rows),
        "shadow_row_count": len(shadow_rows),
        "seller_name_matches": matches,
        "price_matches": matched_prices,
        "mismatches": mismatches[:20],
    }


def _recommended_best_seller(df: pd.DataFrame) -> dict[str, Any]:
    candidates: list[tuple[int, int, str]] = []
    for _, row in df.iterrows():
        seller = str(row.get("Seller Name") or "").strip()
        if not seller:
            continue
        final_price = _parse_int(row.get("Final Price")) or 10**18
        discount_amount = _parse_int(row.get("Discount Amount")) or 0
        candidates.append((final_price, -discount_amount, seller))
    if not candidates:
        return {"available": False}
    candidates.sort(key=lambda t: (t[0], t[1], _norm(t[2])))
    fp, neg_disc, seller = candidates[0]
    return {"available": True, "seller_name": seller, "final_price": fp, "discount_amount": -neg_disc}


def _live_probe(url: str) -> dict[str, Any]:
    if not url:
        return {"requested_url": "", "probed": False, "error": "empty_url"}
    try:
        resp = requests.get(
            url,
            timeout=25,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123 Safari/537.36"
            },
        )
        soup = BeautifulSoup(resp.text or "", "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        return {
            "probed": True,
            "requested_url": url,
            "final_url": resp.url,
            "status_code": resp.status_code,
            "title": title,
            "body_excerpt": soup.get_text(" ", strip=True)[:500],
        }
    except Exception as exc:  # noqa: BLE001
        return {"probed": False, "requested_url": url, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Phase-07 Scenario-02 (Digikala) artifacts.")
    parser.add_argument("--excel", required=True)
    parser.add_argument("--docx", required=True)
    parser.add_argument("--scenario-manifest", required=True)
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    excel_path = Path(args.excel)
    docx_path = Path(args.docx)
    manifest_path = Path(args.scenario_manifest)
    out_path = Path(args.out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    manifest = _load_json(manifest_path, {})
    shadow_parse = _load_shadow_parse_from_manifest(manifest if isinstance(manifest, dict) else {})

    result: dict[str, Any] = {
        "scenario": "phase7_scenario2_digikala",
        "excel_path": str(excel_path),
        "docx_path": str(docx_path),
        "scenario_manifest_path": str(manifest_path),
        "checks": {},
        "taxonomy": [],
        "verdict": "FAIL",
    }

    df, excel_stats = _read_excel(excel_path)
    result["excel_stats"] = excel_stats
    result["checks"]["excel_exists"] = bool(excel_stats.get("exists"))
    result["checks"]["excel_readable"] = bool(excel_stats.get("readable", excel_stats.get("exists", False)))
    result["checks"]["excel_required_columns_exact"] = bool(excel_stats.get("required_columns_exact"))
    result["checks"]["excel_nonempty"] = bool((excel_stats.get("row_count") or 0) >= 1)

    docx_info = _read_docx_recommendation(docx_path)
    result["docx_info"] = docx_info
    result["checks"]["docx_exists"] = bool(docx_info.get("exists"))
    result["checks"]["docx_recommended_seller_present"] = bool(str(docx_info.get("recommended_seller") or "").strip())

    result["shadow_parse_summary"] = {
        "seller_count": int(shadow_parse.get("seller_count", 0) or 0) if isinstance(shadow_parse, dict) else 0,
        "next_data_present": bool(shadow_parse.get("next_data_present")) if isinstance(shadow_parse, dict) else False,
        "title": str(shadow_parse.get("title") or "") if isinstance(shadow_parse, dict) else "",
    }
    result["checks"]["shadow_fetch_present"] = bool(isinstance(manifest, dict) and manifest.get("shadow_search"))
    result["checks"]["shadow_seller_rows_available"] = bool(result["shadow_parse_summary"]["seller_count"] >= 1)

    if isinstance(df, pd.DataFrame):
        compare = _compare_shadow_vs_excel(df, shadow_parse if isinstance(shadow_parse, dict) else {})
        result["shadow_compare"] = compare
        result["checks"]["shadow_seller_overlap_found"] = compare["seller_name_matches"] >= 1
        result["checks"]["shadow_price_consistency"] = (
            compare["seller_name_matches"] == 0 or compare["price_matches"] == compare["seller_name_matches"]
        )
        best = _recommended_best_seller(df)
        result["computed_best"] = best
        rec_name = str(docx_info.get("recommended_seller") or "").strip()
        result["checks"]["docx_logic_consistent"] = (
            (not best.get("available")) or (not rec_name) or _norm(rec_name) == _norm(best.get("seller_name"))
        )
        first_url = ""
        for _, row in df.iterrows():
            first_url = str(row.get("URL") or "").strip()
            if first_url:
                break
        result["live_probe"] = _live_probe(first_url)
        result["checks"]["live_probe_ok"] = bool(
            result["live_probe"].get("probed") and int(result["live_probe"].get("status_code", 0) or 0) in {200, 301, 302, 403}
        )
    else:
        result["shadow_compare"] = {}
        result["computed_best"] = {"available": False}
        result["live_probe"] = {"probed": False, "error": "excel_unavailable"}
        result["checks"]["shadow_seller_overlap_found"] = False
        result["checks"]["shadow_price_consistency"] = False
        result["checks"]["docx_logic_consistent"] = False
        result["checks"]["live_probe_ok"] = False

    token_usage = (manifest or {}).get("token_usage", {}) if isinstance(manifest, dict) else {}
    known_tokens = int(token_usage.get("scenario_total_known_tokens", 0) or 0) if isinstance(token_usage, dict) else 0
    unknown_sources = list(token_usage.get("unknown_token_sources", [])) if isinstance(token_usage, dict) else []
    result["token_usage"] = {
        "known_total_tokens": known_tokens,
        "unknown_token_sources": unknown_sources,
    }
    result["checks"]["token_budget_known_le_5000"] = known_tokens <= 5000
    result["checks"]["token_budget_trace_complete"] = len(unknown_sources) == 0

    if not result["checks"]["token_budget_known_le_5000"]:
        result["taxonomy"].append("F-BUDGET-EXCEEDED")
    if result["checks"]["shadow_seller_rows_available"] and not result["checks"]["shadow_price_consistency"]:
        result["taxonomy"].append("F-HALLUCINATION")
    if result["checks"]["shadow_fetch_present"] and not result["checks"]["shadow_seller_rows_available"]:
        result["taxonomy"].append("F-NONDETERMINISM-SHADOW-MISMATCH")
    if not result["checks"]["docx_logic_consistent"]:
        result["taxonomy"].append("F-TEACHER-CRITIQUE-MISMATCH")
    if not result["checks"]["token_budget_trace_complete"]:
        result["taxonomy"].append("F-LOGGING-TRACE-GAP")

    mandatory_ok = (
        result["checks"]["excel_exists"]
        and result["checks"]["excel_readable"]
        and result["checks"]["excel_required_columns_exact"]
        and result["checks"]["excel_nonempty"]
        and result["checks"]["docx_exists"]
        and result["checks"]["docx_recommended_seller_present"]
        and result["checks"]["docx_logic_consistent"]
        and result["checks"]["token_budget_known_le_5000"]
    )
    if mandatory_ok and result["checks"]["shadow_seller_rows_available"] and result["checks"]["shadow_price_consistency"]:
        result["verdict"] = "PASS"
    elif mandatory_ok and not result["checks"]["shadow_seller_rows_available"]:
        result["verdict"] = "INCONCLUSIVE"
    else:
        result["verdict"] = "FAIL"

    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
