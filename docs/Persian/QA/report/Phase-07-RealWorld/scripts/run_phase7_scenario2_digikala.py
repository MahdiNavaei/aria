"""Phase-07 Scenario-02 (Digikala) ARIA execution harness with shadow fetch."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
import re
from contextlib import suppress
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urlparse

import openpyxl
import requests
from bs4 import BeautifulSoup
from docx import Document

from phase7_common import PHASE_DIR, REPO_ROOT, append_jsonl, desktop_dir, ensure_dir, write_json

LOGGER = logging.getLogger("phase7_s02_digikala")


TARGET_PRODUCT = "گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام"
TARGET_QUERY = (
    "گوشی موبایل سامسونگ مدل Galaxy A17 4G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت - ویتنام"
)
DIGIKALA_PROMPT = (
    "لطفا برو توی سایت www.digikala.com و دقیقا برای محصول "
    f"\"{TARGET_PRODUCT}\" "
    "تمام فروشنده ها را پیدا کن و برای هر فروشنده نام فروشنده، وضعیت تخفیف، مبلغ تخفیف، "
    "قیمت قبل از تخفیف، قیمت نهایی و لینک محصول را استخراج کن و نتیجه را در فایل اکسل در دسکتاپ ذخیره کن."
)
SPEC_COLUMNS = [
    "Seller Name",
    "Has Discount?",
    "Discount Amount",
    "Original Price",
    "Final Price",
    "URL",
]


def _configure_logging(log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.StreamHandler(), logging.FileHandler(log_path, encoding="utf-8")]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=handlers,
        force=True,
    )


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def _shadow_fetch(url: str, out_dir: Path, label: str) -> dict[str, Any]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }
    started = datetime.now(UTC)
    out_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {
        "label": label,
        "requested_url": url,
        "started_at": started.isoformat(),
    }
    try:
        resp = requests.get(url, headers=headers, timeout=35, allow_redirects=True)
        finished = datetime.now(UTC)
        html_bytes = resp.content or b""
        html_path = out_dir / f"{label}.html"
        html_path.write_bytes(html_bytes)
        meta = {
            "label": label,
            "requested_url": url,
            "final_url": resp.url,
            "status_code": resp.status_code,
            "headers": {
                "content_type": resp.headers.get("content-type"),
                "server": resp.headers.get("server"),
            },
            "started_at": started.isoformat(),
            "finished_at": finished.isoformat(),
            "duration_ms": round((finished - started).total_seconds() * 1000, 3),
            "html_path": str(html_path),
            "html_sha256": _sha256_bytes(html_bytes),
            "html_size_bytes": len(html_bytes),
        }
        write_json(out_dir / f"{label}.meta.json", meta)
        result.update(meta)
        result["parse_summary"] = _parse_shadow_sellers(resp.text, resp.url)
        write_json(out_dir / f"{label}.parse.json", result["parse_summary"])
        return result
    except Exception as exc:  # noqa: BLE001
        finished = datetime.now(UTC)
        result.update(
            {
                "error": str(exc),
                "finished_at": finished.isoformat(),
                "duration_ms": round((finished - started).total_seconds() * 1000, 3),
            }
        )
        write_json(out_dir / f"{label}.meta.json", result)
        return result


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _parse_int_from_text(value: str) -> int | None:
    digits = re.sub(r"[^\d]", "", str(value or ""))
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:
        return None


def _format_price(value: int | None) -> str:
    return f"{value:,}" if isinstance(value, int) and value > 0 else ""


def _parse_shadow_sellers(html: str, final_url: str) -> dict[str, Any]:
    """Best-effort parser for Digikala sellers from HTML/embedded JSON."""
    soup = BeautifulSoup(html or "", "html.parser")
    title = _normalize_ws(soup.title.string if soup.title and soup.title.string else "")
    text_blob = _normalize_ws(soup.get_text(" ", strip=True))
    sellers: list[dict[str, Any]] = []

    # Heuristic visible parsing from seller-ish blocks.
    for node in soup.find_all(["div", "section"], limit=1200):
        node_text = _normalize_ws(node.get_text(" ", strip=True))
        if not node_text:
            continue
        if "فروشنده" not in node_text and "seller" not in node_text.lower():
            continue
        if "تومان" not in node_text and "ریال" not in node_text:
            continue
        lines = [item for item in re.split(r"\s{2,}|\n", node_text) if item]
        seller_name = ""
        for cand in lines:
            if "فروشنده" in cand:
                seller_name = cand.replace("فروشنده", "").replace(":", "").strip() or cand.strip()
                break
        prices = re.findall(r"[\d۰-۹٬,]+(?:\s*)(?:تومان|ریال)?", node_text)
        parsed_prices: list[int] = []
        for item in prices:
            n = _parse_int_from_text(item)
            if isinstance(n, int) and n >= 10000:
                parsed_prices.append(n)
        parsed_prices = sorted(set(parsed_prices))
        if not seller_name or not parsed_prices:
            continue
        final_price = parsed_prices[0]
        original_price = parsed_prices[-1] if len(parsed_prices) >= 2 else parsed_prices[0]
        discount_amount = max(0, (original_price - final_price))
        sellers.append(
            {
                "seller_name": seller_name,
                "discount": "yes" if discount_amount > 0 else "no",
                "discount_amount": _format_price(discount_amount) if discount_amount > 0 else "",
                "price_without_discount": _format_price(original_price),
                "price_with_discount": _format_price(final_price),
                "url": final_url,
                "source": "visible_heuristic",
            }
        )
        if len(sellers) >= 20:
            break

    # __NEXT_DATA__ fallback capture for auditability even if parser misses.
    next_data_present = bool(soup.find("script", id="__NEXT_DATA__"))
    return {
        "title": title,
        "final_url": final_url,
        "sellers": sellers,
        "seller_count": len(sellers),
        "next_data_present": next_data_present,
        "text_excerpt": text_blob[:2000],
    }


def _coerce_bool_discount(value: str) -> str:
    lowered = str(value or "").strip().lower()
    if lowered in {"yes", "true", "1"}:
        return "yes"
    if lowered in {"no", "false", "0"}:
        return "no"
    return "unknown"


def _read_rows_from_source_excel(path: Path) -> list[dict[str, str]]:
    workbook = openpyxl.load_workbook(path, data_only=True)
    rows: list[dict[str, str]] = []
    try:
        sheet = workbook["SamsungPrices"] if "SamsungPrices" in workbook.sheetnames else workbook.active
        header = [str(cell.value or "").strip() for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
        idx = {name: i for i, name in enumerate(header)}
        required = {"Seller", "Discount", "PriceWithDiscount", "PriceWithoutDiscount", "URL"}
        if not required.issubset(set(idx)):
            return rows
        for values in sheet.iter_rows(min_row=2, values_only=True):
            if not values:
                continue
            seller = str(values[idx["Seller"]]).strip() if "Seller" in idx and idx["Seller"] < len(values) else ""
            if not seller:
                continue
            discount_flag = str(values[idx["Discount"]]).strip() if "Discount" in idx and idx["Discount"] < len(values) else ""
            price_with = str(values[idx["PriceWithDiscount"]]).strip() if "PriceWithDiscount" in idx and idx["PriceWithDiscount"] < len(values) else ""
            price_without = str(values[idx["PriceWithoutDiscount"]]).strip() if "PriceWithoutDiscount" in idx and idx["PriceWithoutDiscount"] < len(values) else ""
            url = str(values[idx["URL"]]).strip() if "URL" in idx and idx["URL"] < len(values) else ""
            p_final = _parse_int_from_text(price_with) or _parse_int_from_text(price_without)
            p_orig = _parse_int_from_text(price_without) or _parse_int_from_text(price_with)
            discount_amount = ""
            if isinstance(p_orig, int) and isinstance(p_final, int) and p_orig >= p_final:
                diff = p_orig - p_final
                discount_amount = _format_price(diff) if diff > 0 else ""
            rows.append(
                {
                    "Seller Name": seller,
                    "Has Discount?": _coerce_bool_discount(discount_flag),
                    "Discount Amount": discount_amount,
                    "Original Price": _format_price(p_orig) if p_orig else "",
                    "Final Price": _format_price(p_final) if p_final else "",
                    "URL": url,
                }
            )
    finally:
        workbook.close()
    return rows


def _write_spec_excel(path: Path, rows: list[dict[str, str]]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "DigikalaSellers"
    ws.append(SPEC_COLUMNS)
    written = 0
    for row in rows:
        ws.append([row.get(c, "") for c in SPEC_COLUMNS])
        written += 1
    wb.save(path)
    wb.close()
    return {"path": str(path), "rows_written": written, "columns": SPEC_COLUMNS}


def _choose_best_seller(rows: list[dict[str, str]]) -> dict[str, Any]:
    ranked: list[tuple[int, int, dict[str, str]]] = []
    for row in rows:
        final_price = _parse_int_from_text(row.get("Final Price", "")) or 10**18
        original_price = _parse_int_from_text(row.get("Original Price", "")) or final_price
        discount_amount = _parse_int_from_text(row.get("Discount Amount", "")) or max(0, original_price - final_price)
        ranked.append((final_price, -discount_amount, row))
    ranked.sort(key=lambda item: (item[0], item[1], (item[2].get("Seller Name") or "")))
    if not ranked:
        return {"available": False}
    _, _, best = ranked[0]
    return {
        "available": True,
        "seller_name": best.get("Seller Name", ""),
        "final_price": best.get("Final Price", ""),
        "original_price": best.get("Original Price", ""),
        "discount_amount": best.get("Discount Amount", ""),
        "url": best.get("URL", ""),
        "has_discount": best.get("Has Discount?", ""),
    }


async def _generate_recommendation_docx(
    *,
    rows: list[dict[str, str]],
    target_product: str,
    out_path: Path,
    llm_prompt_path: Path,
    llm_response_path: Path,
) -> dict[str, Any]:
    from aria.core.llm import get_llm_client
    from aria.core.llm.base import Message, ModelRole

    best = _choose_best_seller(rows)
    prompt_payload = {
        "target_product": target_product,
        "rows": rows,
        "task": (
            "Recommend the best seller. Prefer cheapest final price. If tie, prefer larger discount. "
            "Return JSON only with keys recommended_seller, rationale_fa, rationale_en, price_summary."
        ),
    }
    llm_prompt_path.parent.mkdir(parents=True, exist_ok=True)
    llm_prompt_path.write_text(json.dumps(prompt_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    llm_meta: dict[str, Any] = {"used": False, "tokens_used": None, "error": None}
    response_content = ""
    parsed_json: dict[str, Any] | None = None
    if rows:
        try:
            client = get_llm_client()
            response = await client.generate(
                messages=[Message(role="user", content=json.dumps(prompt_payload, ensure_ascii=False))],
                role=ModelRole.BRAIN_PERSIAN,
                temperature=0.1,
                max_tokens=900,
            )
            llm_meta["used"] = True
            llm_meta["tokens_used"] = int(getattr(response, "tokens_used", 0) or 0)
            response_content = str(getattr(response, "content", "") or "")
            try:
                start = response_content.find("{")
                end = response_content.rfind("}") + 1
                if start >= 0 and end > start:
                    payload = json.loads(response_content[start:end])
                    if isinstance(payload, dict):
                        parsed_json = payload
            except Exception:
                parsed_json = None
        except Exception as exc:  # noqa: BLE001
            llm_meta["error"] = str(exc)
    llm_response_path.parent.mkdir(parents=True, exist_ok=True)
    llm_response_path.write_text(
        json.dumps(
            {
                "raw_response": response_content,
                "parsed_json": parsed_json,
                "llm_meta": llm_meta,
                "deterministic_best": best,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_heading("Digikala Seller Recommendation", level=1)
    doc.add_paragraph(f"Target Product: {target_product}")
    doc.add_paragraph(f"Generated At (UTC): {datetime.now(UTC).isoformat()}")
    if not rows:
        doc.add_paragraph("No seller rows were extracted by ARIA. Recommendation cannot be produced.")
    else:
        chosen = parsed_json or {}
        rec_name = str(chosen.get("recommended_seller") or best.get("seller_name") or "").strip()
        if not rec_name:
            rec_name = str(best.get("seller_name") or "").strip()
        doc.add_paragraph(f"Recommended Seller: {rec_name}")
        price_summary = str(chosen.get("price_summary") or "").strip()
        if not price_summary and best.get("available"):
            price_summary = (
                f"Final={best.get('final_price','')} | Original={best.get('original_price','')} | "
                f"Discount={best.get('discount_amount','')}"
            )
        doc.add_paragraph(f"Price Summary: {price_summary}")
        rationale_fa = str(chosen.get("rationale_fa") or "").strip()
        rationale_en = str(chosen.get("rationale_en") or "").strip()
        if not rationale_fa:
            rationale_fa = (
                "این پیشنهاد بر اساس کمترین قیمت نهایی استخراج‌شده از فایل اکسل تولید شد. "
                "در صورت مساوی بودن قیمت نهایی، فروشنده با تخفیف بیشتر اولویت گرفت."
            )
        if not rationale_en:
            rationale_en = (
                "This recommendation is based on the lowest extracted final price. "
                "If final prices tie, the seller with a larger discount is preferred."
            )
        doc.add_paragraph("Rationale (FA):")
        doc.add_paragraph(rationale_fa)
        doc.add_paragraph("Rationale (EN):")
        doc.add_paragraph(rationale_en)
    doc.save(out_path)
    return {"docx_path": str(out_path), "llm": llm_meta, "deterministic_best": best}


async def _run(args: argparse.Namespace) -> int:
    runtime_dir = ensure_dir(Path(args.runtime_dir).resolve())
    shadow_dir = ensure_dir(Path(args.shadow_dir).resolve())
    desktop = desktop_dir()
    log_path = runtime_dir / "scenario2_digikala_aria_execution.log"
    _configure_logging(log_path)

    # Import late after sys.path setup from phase7_common.
    import scripts.e2e.run_windows_real_world_scenarios as rw
    from aria.config import get_settings
    from aria.core.brain.nodes.executor import ExecutorNode
    from aria.core.brain.nodes.hitl import HITLNode
    from aria.core.brain.nodes.observer import ObserverNode
    from aria.core.brain.nodes.planner import PlannerNode
    from aria.core.brain.nodes.reasoner import ReasonerNode
    from aria.core.brain.state import serialize_state
    from aria.core.eye.eye import Eye
    from aria.core.eye.vlm import VLMAnalyzer
    from aria.core.hand import Capability, CapabilityResult, get_hand
    from aria.core.hand.executor import get_hand_executor
    from aria.core.hand.safety_matrix import SafetyDecision
    from aria.core.learning import lessons as learning_lessons
    from aria.core.policy_wall.engine import get_policy_wall_engine
    from aria.core.teacher_judge.kafka_contracts import TeacherJudgeKafkaProducer
    from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
    from aria.teacher.analyzer import TeacherAnalyzer
    from aria.teacher.client import TeacherClient
    from aria.utils.events import EventEmitter

    # Shadow fetch at scenario start (spec requirement).
    search_url = f"https://www.digikala.com/search/?q={quote_plus(TARGET_QUERY)}"
    shadow_search = _shadow_fetch(search_url, shadow_dir, "shadow_search_start")

    # Monkey-patch target constants for exact Phase-07 product/query.
    rw.TARGET_DIGIKALA_PRODUCT = TARGET_PRODUCT
    rw.DIGIKALA_SCENARIO_EXACT_GOAL = DIGIKALA_PROMPT

    captured_final_state: dict[str, Any] = {}
    injected_human_approvals: list[dict[str, Any]] = []
    policy_tool_override_meta: dict[str, Any] = {}
    safety_matrix_override_events: list[dict[str, Any]] = []
    web_agent_bridge_events: list[dict[str, Any]] = []
    diagnostics_enabled = bool(args.deep_diagnostics)
    diagnostics_dir = ensure_dir(runtime_dir / "diagnostics")
    diag_paths = {
        "brain": diagnostics_dir / "scenario2_brain_diagnostics.jsonl",
        "eye": diagnostics_dir / "scenario2_eye_diagnostics.jsonl",
        "learning": diagnostics_dir / "scenario2_learning_diagnostics.jsonl",
        "teacher_judge": diagnostics_dir / "scenario2_teacher_judge_diagnostics.jsonl",
        "events": diagnostics_dir / "scenario2_event_diagnostics.jsonl",
    }
    diag_counts: dict[str, int] = {name: 0 for name in diag_paths}
    diag_category_counts: dict[str, dict[str, int]] = {name: {} for name in diag_paths}
    diagnostics_patch_failures: list[dict[str, Any]] = []

    def _enum_text(value: Any) -> str:
        return str(getattr(value, "value", value) or "") if value is not None else ""

    def _safe_json_value(value: Any, *, limit: int = 400) -> Any:
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, str):
            return value[:limit]
        if isinstance(value, dict):
            out: dict[str, Any] = {}
            for idx, (k, v) in enumerate(value.items()):
                if idx >= 20:
                    out["__truncated__"] = True
                    break
                out[str(k)] = _safe_json_value(v, limit=limit)
            return out
        if isinstance(value, (list, tuple)):
            out_list = [_safe_json_value(v, limit=limit) for v in list(value)[:20]]
            if len(value) > 20:
                out_list.append({"__truncated__": True})
            return out_list
        return str(value)[:limit]

    async def _capture_page_readiness_probe(page: Any, *, stage: str) -> dict[str, Any]:  # noqa: ANN401
        if page is None:
            return {"stage": stage, "error": "page_missing"}
        try:
            probe = await page.evaluate(
                """
() => {
  const q = (sel) => {
    try { return document.querySelectorAll(sel).length; } catch { return -1; }
  };
  const text = (document.body && document.body.innerText) ? document.body.innerText : '';
  const normalize = (v) => (v || '').replace(/\\s+/g, ' ').trim();
  const anchors = Array.from(document.querySelectorAll('a[href]'));
  const hrefs = anchors.map((a) => String(a.href || '')).filter(Boolean);
  const productLike = hrefs.filter((href) => /\\/product\\/|dkp-|sku=|\\/p\\//i.test(href));
  const loadingMarkers = [
    q("[class*='skeleton']"),
    q("[data-testid*='skeleton']"),
    q("[class*='loading']"),
    q("[class*='spinner']"),
    q("[aria-busy='true']"),
  ];
  return {
    url: window.location.href || '',
    title: document.title || '',
    ready_state: document.readyState || '',
    next_data_present: !!document.querySelector('#__NEXT_DATA__'),
    anchor_count: anchors.length,
    product_like_anchor_count: productLike.length,
    body_text_len: text.length,
    body_child_count: document.body ? document.body.children.length : 0,
    loading_marker_count: loadingMarkers.filter((v) => typeof v === 'number' && v > 0).reduce((a, b) => a + b, 0),
    search_keyword_hits: [
      'جستجو',
      'فروشگاه اینترنتی دیجی‌کالا',
      'فیلتر',
      'نتیجه'
    ].filter((kw) => normalize(text).includes(kw)),
    sample_product_hrefs: productLike.slice(0, 8),
  };
}
                """,
            )
        except Exception as exc:  # noqa: BLE001
            return {"stage": stage, "error": f"probe_failed:{exc}"}
        if not isinstance(probe, dict):
            return {"stage": stage, "error": "probe_invalid"}
        probe["stage"] = stage
        return probe

    def _snapshot_capture_signals(snapshot: dict[str, Any], *, target_query: str) -> dict[str, Any]:
        if not isinstance(snapshot, dict):
            return {"error": "snapshot_not_dict"}
        if snapshot.get("error"):
            return {"error": str(snapshot.get("error") or "")}
        links_raw = snapshot.get("links")
        links = [item for item in links_raw if isinstance(item, dict)] if isinstance(links_raw, list) else []
        actions = snapshot.get("actions")
        inputs = snapshot.get("inputs")
        text = str(snapshot.get("text") or "")
        product_links: list[dict[str, Any]] = []
        target_tokens = rw._tokenize_fa_en(target_query) if hasattr(rw, "_tokenize_fa_en") else set()
        for idx, link in enumerate(links):
            href = str(link.get("href") or "")
            link_text = str(link.get("text") or "")
            lower_href = href.lower()
            if any(pattern in lower_href for pattern in ("/product/", "dkp-", "sku=", "/p/")):
                haystack_tokens = rw._tokenize_fa_en(f"{link_text} {href}") if hasattr(rw, "_tokenize_fa_en") else set()
                overlap = len(target_tokens & haystack_tokens) if target_tokens else 0
                product_links.append(
                    {
                        "index": idx,
                        "href": href,
                        "text": link_text[:180],
                        "target_overlap": overlap,
                    }
                )
        product_links_sorted = sorted(
            product_links,
            key=lambda item: (int(item.get("target_overlap", 0)), -int(item.get("index", 0))),
            reverse=True,
        )
        return {
            "url": str(snapshot.get("url") or ""),
            "title": str(snapshot.get("title") or "")[:240],
            "links_count": len(links),
            "actions_count": len(actions) if isinstance(actions, list) else 0,
            "inputs_count": len(inputs) if isinstance(inputs, list) else 0,
            "text_length": len(text),
            "has_next_data_text_marker": "__NEXT_DATA__" in text,
            "target_token_count": len(target_tokens),
            "product_like_links_count": len(product_links),
            "product_like_links_top": _safe_json_value(product_links_sorted[:12], limit=220),
        }

    def _candidate_score_breakdown(
        *,
        target_query: str,
        link: dict[str, Any],
        current_host: str,
        index: int,
    ) -> dict[str, Any]:
        href = str(link.get("href") or "").strip()
        text = str(link.get("text") or "").strip()
        target_tokens = rw._tokenize_fa_en(target_query)
        strong_tokens = rw._strong_target_tokens(target_query)
        numeric_tokens = rw._numeric_target_tokens(target_query)
        haystack_tokens = rw._tokenize_fa_en(f"{text} {href}")
        overlap = len(target_tokens & haystack_tokens)
        strong_overlap = len(strong_tokens & haystack_tokens) if strong_tokens else 0
        numeric_overlap = len(numeric_tokens & haystack_tokens) if numeric_tokens else 0
        score = 0
        score += overlap * 10
        score += strong_overlap * 14
        score += numeric_overlap * 18
        penalty_no_strong = 0
        penalty_no_numeric = 0
        if strong_tokens and strong_overlap == 0:
            penalty_no_strong = 18
            score -= penalty_no_strong
        if numeric_tokens and numeric_overlap == 0:
            penalty_no_numeric = 24
            score -= penalty_no_numeric
        lower_href = href.lower()
        penalty_non_product = 0
        if any(pattern in lower_href for pattern in ("/search", "/best-selling", "/tag/", "/tags/", "/faq", "/help")):
            penalty_non_product = 8
            score -= penalty_non_product
        bonus_detailish = 0
        if any(pattern in lower_href for pattern in ("/product/", "/item/", "/details", "/dp/", "/p/", "sku=", "dkp-")):
            bonus_detailish = 8
            score += bonus_detailish
        bonus_host = 0
        if current_host and current_host in lower_href:
            bonus_host = 3
            score += bonus_host
        bonus_abs = 0
        if lower_href.startswith(("https://", "http://")):
            bonus_abs = 1
            score += bonus_abs
        return {
            "index": int(index),
            "href": href,
            "text": text[:220],
            "score_total": int(score),
            "terms": {
                "overlap": int(overlap),
                "strong_overlap": int(strong_overlap),
                "numeric_overlap": int(numeric_overlap),
                "penalty_no_strong": int(penalty_no_strong),
                "penalty_no_numeric": int(penalty_no_numeric),
                "penalty_non_product": int(penalty_non_product),
                "bonus_detailish": int(bonus_detailish),
                "bonus_host": int(bonus_host),
                "bonus_absolute_url": int(bonus_abs),
            },
            "hints": {
                "looks_like_product_url": bool(bonus_detailish),
                "contains_samsung": ("samsung" in lower_href) or ("سامسونگ" in text),
                "contains_a17": ("a17" in lower_href) or ("a17" in text.lower()),
                "contains_redmi": ("redmi" in lower_href) or ("redmi" in text.lower()) or ("ردمی" in text),
                "contains_xiaomi": ("xiaomi" in lower_href) or ("شیائومی" in text),
            },
        }

    def _candidate_selection_diagnostics(
        *,
        target_query: str,
        links: list[dict[str, Any]],
        current_host: str,
        selected_url: str,
        topn: int = 12,
    ) -> dict[str, Any]:
        scored: list[dict[str, Any]] = []
        for idx, link in enumerate(links[:1200]):
            if not isinstance(link, dict):
                continue
            href = str(link.get("href") or "").strip()
            if not href:
                continue
            scored.append(
                _candidate_score_breakdown(
                    target_query=target_query,
                    link=link,
                    current_host=current_host,
                    index=idx,
                )
            )
        scored_sorted = sorted(
            scored,
            key=lambda item: (int(item.get("score_total", -999999)), -int(item.get("index", 0))),
            reverse=True,
        )
        selected_index = -1
        selected_score = None
        for rank, item in enumerate(scored_sorted, start=1):
            if str(item.get("href") or "") == str(selected_url or ""):
                selected_index = rank
                selected_score = int(item.get("score_total", 0))
                break
        top_scores = [int(item.get("score_total", 0)) for item in scored_sorted[:3]]
        score_gap_top1_top2 = None
        if len(top_scores) >= 2:
            score_gap_top1_top2 = int(top_scores[0] - top_scores[1])
        confidence = "none"
        if scored_sorted:
            if score_gap_top1_top2 is None:
                confidence = "single_candidate"
            elif score_gap_top1_top2 >= 20:
                confidence = "high"
            elif score_gap_top1_top2 >= 8:
                confidence = "medium"
            else:
                confidence = "low"
        target_tokens = rw._tokenize_fa_en(target_query) if hasattr(rw, "_tokenize_fa_en") else set()
        product_like_count = 0
        for item in scored_sorted:
            if bool(((item.get("hints") or {}).get("looks_like_product_url"))):
                product_like_count += 1
        return {
            "links_count_input": len(links),
            "scored_count": len(scored_sorted),
            "product_like_scored_count": int(product_like_count),
            "target_token_count": len(target_tokens),
            "selected_url": str(selected_url or ""),
            "selected_rank": int(selected_index),
            "selected_score": selected_score,
            "top_scores": top_scores,
            "score_gap_top1_top2": score_gap_top1_top2,
            "selection_confidence": confidence,
            "top_candidates": _safe_json_value(scored_sorted[:topn], limit=240),
        }

    def _classify_bridge_failure(
        *,
        bridge_record: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if rows:
            return {"code": "success", "reason": "rows_extracted"}
        steps = bridge_record.get("steps") if isinstance(bridge_record.get("steps"), list) else []
        selection_diag = bridge_record.get("selection_diagnostics") if isinstance(bridge_record.get("selection_diagnostics"), dict) else {}
        candidate_url = str(bridge_record.get("candidate_url") or "")
        snapshot_after_search = next((s for s in steps if isinstance(s, dict) and s.get("action") == "snapshot_after_search"), {})
        extracted_after_search = next((s for s in steps if isinstance(s, dict) and s.get("action") == "extract_snapshot_rows"), {})
        search_signals = snapshot_after_search.get("capture_signals") if isinstance(snapshot_after_search, dict) else {}
        links_count = int((search_signals or {}).get("links_count", 0) or 0) if isinstance(search_signals, dict) else 0
        product_like_links_count = int((search_signals or {}).get("product_like_links_count", 0) or 0) if isinstance(search_signals, dict) else 0
        loading_marker_count = 0
        readiness = snapshot_after_search.get("readiness_probe") if isinstance(snapshot_after_search, dict) else {}
        if isinstance(readiness, dict):
            loading_marker_count = int(readiness.get("loading_marker_count", 0) or 0)
        seller_click_success = any(
            bool(s.get("success"))
            for s in steps
            if isinstance(s, dict) and s.get("action") == "seller_surface_click_probe"
        )
        if links_count == 0:
            return {"code": "candidate_set_empty", "reason": "snapshot.links_empty_after_search"}
        if product_like_links_count == 0:
            return {"code": "candidate_set_no_product_links", "reason": "snapshot.links_no_product_like_urls"}
        if loading_marker_count > 0 and int(extracted_after_search.get("rows_found", 0) or 0) == 0:
            return {"code": "search_snapshot_not_ready_possible_hydration_race", "reason": "loading_markers_present_rows_zero"}
        if not candidate_url:
            return {"code": "candidate_selection_failed", "reason": "no_candidate_url_from_snapshot_links"}
        if str(selection_diag.get("selection_confidence") or "") == "low":
            return {"code": "candidate_selection_low_confidence_rows_zero", "reason": "low_confidence_selected_candidate_and_zero_rows"}
        if seller_click_success:
            return {"code": "seller_surface_interaction_succeeded_but_rows_zero", "reason": "seller_probe_click_success_without_rows"}
        return {"code": "bridge_no_rows_untyped", "reason": "rows_zero_after_candidate_and_probes"}

    def _bridge_selection_confidence_score(label: str) -> float:
        mapping = {
            "high": 0.9,
            "medium": 0.7,
            "low": 0.45,
            "single_candidate": 0.8,
            "none": 0.0,
        }
        return float(mapping.get(str(label or "").strip().lower(), 0.0))

    def _bridge_root_cause_features(
        *,
        failure_classification: dict[str, Any],
        bridge_record: dict[str, Any],
        rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        code = str((failure_classification or {}).get("code") or "bridge_no_rows_untyped")
        steps = bridge_record.get("steps") if isinstance(bridge_record.get("steps"), list) else []
        search_snapshot = next((s for s in steps if isinstance(s, dict) and s.get("action") == "snapshot_after_search"), {})
        candidate_snapshot = next((s for s in steps if isinstance(s, dict) and s.get("action") == "snapshot_after_candidate_nav"), {})
        seller_click_success = any(
            bool(s.get("success"))
            for s in steps
            if isinstance(s, dict) and s.get("action") == "seller_surface_click_probe"
        )
        selected_conf = str(((bridge_record.get("selection_diagnostics") or {}) if isinstance(bridge_record.get("selection_diagnostics"), dict) else {}).get("selection_confidence") or "")
        mapping: dict[str, dict[str, Any]] = {
            "success": {
                "failure_stage": "none",
                "failure_type": "none",
                "deterministic_vs_nondeterministic": "deterministic",
                "readiness_state": "sufficient",
                "effect_observed": True,
                "classification_confidence": 0.95,
            },
            "candidate_set_empty": {
                "failure_stage": "candidate_extraction",
                "failure_type": "candidate_set_incomplete",
                "failure_subtype": "links_empty_after_search",
                "deterministic_vs_nondeterministic": "unknown",
                "readiness_state": "insufficient",
                "effect_observed": False,
                "preconditions_missing": ["search_results_links_present"],
                "classification_confidence": 0.85,
            },
            "candidate_set_no_product_links": {
                "failure_stage": "candidate_extraction",
                "failure_type": "candidate_set_incomplete",
                "failure_subtype": "no_product_like_links",
                "deterministic_vs_nondeterministic": "unknown",
                "readiness_state": "partial",
                "effect_observed": False,
                "preconditions_missing": ["product_like_links_present"],
                "classification_confidence": 0.8,
            },
            "search_snapshot_not_ready_possible_hydration_race": {
                "failure_stage": "candidate_extraction",
                "failure_type": "not_ready",
                "failure_subtype": "hydration_race_possible",
                "deterministic_vs_nondeterministic": "nondeterministic",
                "readiness_state": "insufficient",
                "effect_observed": False,
                "preconditions_missing": ["search_results_hydrated"],
                "classification_confidence": 0.75,
            },
            "candidate_selection_failed": {
                "failure_stage": "candidate_selection",
                "failure_type": "candidate_selection_failed",
                "deterministic_vs_nondeterministic": "deterministic",
                "readiness_state": "partial",
                "effect_observed": False,
                "preconditions_missing": ["candidate_url_selected"],
                "classification_confidence": 0.9,
            },
            "candidate_selection_low_confidence_rows_zero": {
                "failure_stage": "candidate_selection",
                "failure_type": "wrong_target_risk",
                "failure_subtype": "low_confidence_selection",
                "deterministic_vs_nondeterministic": "unknown",
                "readiness_state": "partial",
                "effect_observed": False,
                "classification_confidence": 0.7,
            },
            "seller_surface_interaction_succeeded_but_rows_zero": {
                "failure_stage": "seller_extraction",
                "failure_type": "parse_miss_or_hidden_data",
                "failure_subtype": "seller_surface_interacted_rows_zero",
                "deterministic_vs_nondeterministic": "unknown",
                "readiness_state": "seller_surface_interacted",
                "effect_observed": False,
                "preconditions_missing": ["seller_rows_visible_or_network_capture"],
                "classification_confidence": 0.8,
            },
            "bridge_no_rows_untyped": {
                "failure_stage": "bridge_extraction",
                "failure_type": "unknown",
                "deterministic_vs_nondeterministic": "unknown",
                "readiness_state": "unknown",
                "effect_observed": False,
                "classification_confidence": 0.3,
                "missing_evidence_flags": ["typed_bridge_failure_specificity"],
            },
        }
        base = dict(mapping.get(code, mapping["bridge_no_rows_untyped"]))
        base.setdefault("root_cause_hypotheses", [])
        base.setdefault("missing_evidence_flags", [])
        base.setdefault("preconditions_missing", [])
        base["domain_facet"] = {
            "qa_bridge_failure_code": code,
            "selected_confidence_label": selected_conf,
            "seller_probe_click_success": bool(seller_click_success),
            "rows_found": len(rows),
            "search_snapshot_url": str(search_snapshot.get("url") or ""),
            "candidate_snapshot_url": str(candidate_snapshot.get("url") or ""),
        }
        return base

    def _bridge_decision_context_summary(
        *,
        bridge_record: dict[str, Any],
        failure_classification: dict[str, Any],
    ) -> dict[str, Any]:
        selection_diag = bridge_record.get("selection_diagnostics") if isinstance(bridge_record.get("selection_diagnostics"), dict) else {}
        selected_url = str(bridge_record.get("candidate_url") or "")
        selected_conf_label = str(selection_diag.get("selection_confidence") or "none")
        selected_rank = int(selection_diag.get("selected_rank", -1) or -1)
        scored_count = int(selection_diag.get("scored_count", 0) or 0)
        reason_codes: list[str] = []
        if selected_url:
            reason_codes.append("candidate_selected")
        else:
            reason_codes.append("candidate_not_selected")
        if selected_conf_label:
            reason_codes.append(f"confidence_{selected_conf_label}")
        if selected_rank > 1:
            reason_codes.append("non_top_candidate_selected")
        if selected_rank < 0 and scored_count > 0:
            reason_codes.append("selected_not_found_in_scored_set")
        failure_code = str((failure_classification or {}).get("code") or "")
        if failure_code:
            reason_codes.append(f"bridge_failure_{failure_code}")
        return {
            "decision_id": f"qa_bridge_candidate_selection:{hashlib.sha256((selected_url + str(bridge_record.get('derived_query') or '')).encode('utf-8')).hexdigest()[:12]}",
            "decision_type": "candidate_selection",
            "inputs_summary": {
                "derived_query": str(bridge_record.get("derived_query") or "")[:240],
                "links_count_input": int(selection_diag.get("links_count_input", 0) or 0),
                "scored_count": scored_count,
                "product_like_scored_count": int(selection_diag.get("product_like_scored_count", 0) or 0),
                "target_token_count": int(selection_diag.get("target_token_count", 0) or 0),
            },
            "selected_option": selected_url or None,
            "selection_confidence": _bridge_selection_confidence_score(selected_conf_label),
            "selection_reason_codes": reason_codes,
            "alternatives_count": scored_count,
            "top_alternatives": _safe_json_value(selection_diag.get("top_candidates") or [], limit=220),
            "fallback_used": True,
            "fallback_reason": "snapshot_extract_zero_rows_after_search",
            "score_breakdown_ref": "selection_diagnostics.json",
        }

    def _build_bridge_contract_payload_fields(
        *,
        runtime_dir: Path,
        bridge_record: dict[str, Any],
        rows: list[dict[str, Any]],
        failure_classification: dict[str, Any],
        context: Any,  # noqa: ANN401
        final_url: str,
    ) -> dict[str, Any]:
        from aria.core.learning.qa_bridge_compliance import build_qa_bridge_contract_payload  # noqa: PLC0415

        trace_id = str(getattr(context, "trace_id", "") or "")
        run_id = str(getattr(context, "session_id", "") or "")
        step_id = str(getattr(context, "step_id", "") or "")
        domain = str(getattr(context, "domain", "") or "web")
        producer_name = "qa_bridge.phase7.digikala.web_agent"
        selection_diag = bridge_record.get("selection_diagnostics") if isinstance(bridge_record.get("selection_diagnostics"), dict) else {}
        decision_ctx = _bridge_decision_context_summary(
            bridge_record=bridge_record,
            failure_classification=failure_classification,
        )
        root_cause = _bridge_root_cause_features(
            failure_classification=failure_classification,
            bridge_record=bridge_record,
            rows=rows,
        )
        summary_payload = {
            "qa_bridge": "phase7_scenario2_digikala_web_agent",
            "success": bool(rows),
            "rows_found": len(rows),
            "failure_classification": _safe_json_value(failure_classification),
            "derived_query": str(bridge_record.get("derived_query") or "")[:240],
            "candidate_url": str(bridge_record.get("candidate_url") or ""),
            "final_url": str(final_url or ""),
            "selection_diagnostics_summary": {
                "selection_confidence": str(selection_diag.get("selection_confidence") or ""),
                "selected_rank": int(selection_diag.get("selected_rank", -1) or -1),
                "scored_count": int(selection_diag.get("scored_count", 0) or 0),
                "product_like_scored_count": int(selection_diag.get("product_like_scored_count", 0) or 0),
            },
            "steps_count": len(bridge_record.get("steps") or []) if isinstance(bridge_record.get("steps"), list) else 0,
        }
        artifacts = {
            "bridge_record.json": _safe_json_value(bridge_record, limit=240),
            "selection_diagnostics.json": _safe_json_value(selection_diag, limit=240),
            "failure_classification.json": _safe_json_value(failure_classification, limit=240),
            "rows_preview.json": _safe_json_value(rows[:20], limit=240),
        }
        base_artifact_dir = ensure_dir(runtime_dir / "qa_bridge_evidence" / "phase7_scenario2_web_agent")
        return build_qa_bridge_contract_payload(
            base_artifact_dir=base_artifact_dir,
            producer_name=producer_name,
            domain=domain,
            capability="web.agent",
            capture_stage="bridge_finalization",
            trace_id=trace_id or None,
            run_id=run_id or None,
            step_id=step_id or None,
            execution_id=(f"{trace_id}:{step_id}" if trace_id or step_id else None),
            redaction_status="redacted",
            evidence_quality_score=(0.9 if rows else 0.75),
            summary=summary_payload,
            artifacts=artifacts,
            redaction_report={"redacted": True, "policy": "qa_bridge_safe_json_value_truncation"},
            decision_context_summary=decision_ctx,
            root_cause_features=root_cause,
            supports_teacher_trigger_trace=False,
            supports_learning_effect_trace=False,
            contract_version="learning_plane.v1.qa_bridge.phase7",
        )

    def _phase43_55_runtime_signal_summary(final_state_snapshot: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(final_state_snapshot, dict):
            return {"available": False, "reason": "final_state_not_dict"}
        execution_history = final_state_snapshot.get("execution_history")
        records = execution_history if isinstance(execution_history, list) else []
        counters = {
            "execution_history_count": len(records),
            "records_with_semantic_signal": 0,
            "records_with_unified_failure": 0,
            "records_with_state_diff": 0,
            "records_with_world_model": 0,
            "records_with_adaptive_decision": 0,
            "records_with_learning_driven_summary": 0,
            "records_with_state_sufficiency": 0,
            "records_with_observation_fabric": 0,
        }
        examples: list[dict[str, Any]] = []
        for idx, rec in enumerate(records[:60]):
            if not isinstance(rec, dict):
                continue
            result = rec.get("result") if isinstance(rec.get("result"), dict) else rec
            has_semantic = any(k in result for k in ("semantic_success", "semantic_reason", "structured_outcome_summary"))
            has_unified = "unified_failure_type" in result
            has_state_diff = "state_diff_report" in result
            has_world = any(k in result for k in ("predicted_trajectory_scores", "world_model_delta_summary"))
            has_adaptive = "adaptive_decision_summary" in result
            has_learning53 = any(
                k in result
                for k in (
                    "learning_signal_fusion_summary",
                    "learning_driven_planning_summary",
                    "policy_application_summary",
                    "skill_influence_summary",
                    "world_model_influence_summary",
                    "go_no_go_readiness_summary",
                )
            )
            has_state_suff = "state_sufficiency_summary" in result
            has_obs55 = "observation_fabric_summary" in result
            counters["records_with_semantic_signal"] += int(has_semantic)
            counters["records_with_unified_failure"] += int(has_unified)
            counters["records_with_state_diff"] += int(has_state_diff)
            counters["records_with_world_model"] += int(has_world)
            counters["records_with_adaptive_decision"] += int(has_adaptive)
            counters["records_with_learning_driven_summary"] += int(has_learning53)
            counters["records_with_state_sufficiency"] += int(has_state_suff)
            counters["records_with_observation_fabric"] += int(has_obs55)
            if idx < 8:
                examples.append(
                    {
                        "index": idx,
                        "capability": str(rec.get("capability") or result.get("capability") or ""),
                        "success": bool(rec.get("success")) if "success" in rec else bool(result.get("success")) if "success" in result else None,
                        "signal_flags": {
                            "semantic": has_semantic,
                            "unified_failure": has_unified,
                            "state_diff": has_state_diff,
                            "world_model": has_world,
                            "adaptive": has_adaptive,
                            "learning53": has_learning53,
                            "state_sufficiency": has_state_suff,
                            "observation_fabric": has_obs55,
                        },
                    }
                )
        last_result = final_state_snapshot.get("last_result")
        last_result_keys = sorted(last_result.keys())[:120] if isinstance(last_result, dict) else []
        return {
            "available": True,
            **counters,
            "examples": examples,
            "last_result_keys_sample": last_result_keys,
        }

    def _diag_write(stream: str, payload: dict[str, Any]) -> None:
        if not diagnostics_enabled:
            return
        record = {"ts": datetime.now(UTC).isoformat(), **payload}
        try:
            append_jsonl(diag_paths[stream], record)
            diag_counts[stream] = int(diag_counts.get(stream, 0)) + 1
            kind = str(record.get("kind") or "unknown")
            bucket = diag_category_counts.setdefault(stream, {})
            bucket[kind] = int(bucket.get(kind, 0)) + 1
        except Exception as exc:  # noqa: BLE001
            diagnostics_patch_failures.append(
                {
                    "ts": datetime.now(UTC).isoformat(),
                    "stream": stream,
                    "error": str(exc),
                    "payload_kind": str(payload.get("kind") or ""),
                }
            )

    def _state_summary(state: Any) -> dict[str, Any]:
        if not isinstance(state, dict):
            return {"state_type": type(state).__name__}
        plan = state.get("plan")
        current_step = getattr(plan, "current_step", None) if plan is not None else None
        memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
        retrieved = memory_context.get("retrieved_lessons") if isinstance(memory_context, dict) else None
        retrieved_counts = memory_context.get("retrieved_lessons_counts") if isinstance(memory_context, dict) else None
        obs = state.get("current_observation") if isinstance(state.get("current_observation"), dict) else {}
        return {
            "session_id": str(state.get("session_id") or ""),
            "trace_id": str(state.get("trace_id") or ""),
            "task_status": _enum_text(state.get("task_status")),
            "error": str(state.get("error") or "")[:300],
            "error_code": str(state.get("error_code") or "")[:120],
            "plan_attempts": int(state.get("plan_attempts", 0) or 0),
            "todo_revision": int(state.get("todo_revision", 0) or 0),
            "execution_history_count": len(state.get("execution_history") or []),
            "observations_history_count": len(state.get("observations_history") or []),
            "step_id": str(getattr(current_step, "step_id", "") or ""),
            "capability": str(getattr(current_step, "capability", "") or ""),
            "observation_state": str(obs.get("state") or "") if isinstance(obs, dict) else "",
            "observation_url": str(obs.get("page_url") or "")[:240] if isinstance(obs, dict) else "",
            "observation_has_captcha": bool(obs.get("has_captcha")) if isinstance(obs, dict) else False,
            "retrieved_lessons_count": len(retrieved) if isinstance(retrieved, list) else 0,
            "retrieved_lessons_counts": _safe_json_value(retrieved_counts if isinstance(retrieved_counts, dict) else {}),
        }

    def _update_summary(update: Any) -> dict[str, Any]:
        if not isinstance(update, dict):
            return {"update_type": type(update).__name__}
        current_observation = update.get("current_observation")
        hitl_request = update.get("hitl_request")
        mem = update.get("memory_context")
        mem_counts = mem.get("retrieved_lessons_counts") if isinstance(mem, dict) else None
        return {
            "keys": sorted(str(k) for k in update.keys()),
            "task_status": _enum_text(update.get("task_status")),
            "error": str(update.get("error") or "")[:300],
            "error_code": str(update.get("error_code") or "")[:120],
            "has_hitl_request": bool(hitl_request),
            "hitl_reason": str(getattr(hitl_request, "reason", "") or "")[:200] if hitl_request is not None else "",
            "has_observation": isinstance(current_observation, dict),
            "observation_state": str((current_observation or {}).get("state") or "") if isinstance(current_observation, dict) else "",
            "observation_url": str((current_observation or {}).get("page_url") or "")[:240] if isinstance(current_observation, dict) else "",
            "retrieved_lessons_counts": _safe_json_value(mem_counts if isinstance(mem_counts, dict) else {}),
        }

    def _install_async_node_diag(cls, stream: str, node_name: str):  # type: ignore[no-untyped-def]
        original = cls.__call__

        async def _wrapped(self, state, *a, **kw):  # type: ignore[no-untyped-def]
            call_ctx = _state_summary(state)
            _diag_write(stream, {"kind": "node_enter", "node": node_name, "state": call_ctx})
            t0 = datetime.now(UTC)
            try:
                out = await original(self, state, *a, **kw)
                t1 = datetime.now(UTC)
                _diag_write(
                    stream,
                    {
                        "kind": "node_exit",
                        "node": node_name,
                        "duration_ms": round((t1 - t0).total_seconds() * 1000, 3),
                        "state_before": call_ctx,
                        "update": _update_summary(out),
                    },
                )
                return out
            except asyncio.CancelledError:
                t1 = datetime.now(UTC)
                _diag_write(stream, {"kind": "node_cancelled", "node": node_name, "duration_ms": round((t1 - t0).total_seconds() * 1000, 3), "state_before": call_ctx})
                raise
            except Exception as exc:  # noqa: BLE001
                t1 = datetime.now(UTC)
                _diag_write(stream, {"kind": "node_error", "node": node_name, "duration_ms": round((t1 - t0).total_seconds() * 1000, 3), "state_before": call_ctx, "error": str(exc)})
                raise

        cls.__call__ = _wrapped  # type: ignore[assignment]
        return original

    original_event_emit = EventEmitter.emit
    original_node_calls: dict[str, Any] = {}
    original_eye_observe = Eye.observe
    original_vlm_analyze = VLMAnalyzer.analyze
    original_learning_funcs: dict[str, Any] = {}
    original_teacher_analyzer_analyze = TeacherAnalyzer.analyze_trace
    original_teacher_client_analyze = TeacherClient.analyze_trace
    original_tj_pipeline_run = TeacherJudgeMiniPipeline.run_high_impact
    original_tj_produce = TeacherJudgeKafkaProducer.produce

    original_persist = rw._persist_brain_state_snapshot
    hand_executor = get_hand_executor()
    original_hand_execute = hand_executor.execute
    original_safety_matrix_evaluate = hand_executor._safety_matrix.evaluate
    policy_tools_env_original = os.environ.get("POLICY_WALL_ALLOWLIST_TOOLS")
    hand = await get_hand()
    browser_adapter = hand.browser_adapter
    original_browser_execute_capability = (
        browser_adapter._execute_capability if browser_adapter is not None else None
    )

    if diagnostics_enabled:
        try:
            original_node_calls = {
                "PlannerNode": _install_async_node_diag(PlannerNode, "brain", "planner"),
                "ObserverNode": _install_async_node_diag(ObserverNode, "brain", "observer"),
                "ReasonerNode": _install_async_node_diag(ReasonerNode, "brain", "reasoner"),
                "ExecutorNode": _install_async_node_diag(ExecutorNode, "brain", "executor"),
                "HITLNode": _install_async_node_diag(HITLNode, "brain", "hitl"),
            }
        except Exception as exc:  # noqa: BLE001
            diagnostics_patch_failures.append({"component": "brain_nodes", "error": str(exc)})

        async def _eye_observe_diag(self, domain, context=None, source="browser"):  # type: ignore[no-untyped-def]
            ctx = dict(context or {})
            started_at = datetime.now(UTC)
            _diag_write(
                "eye",
                {
                    "kind": "eye_observe_enter",
                    "domain": str(domain or ""),
                    "source": str(source or ""),
                    "context_goal_excerpt": str(ctx.get("goal") or "")[:240],
                    "context_step": str(ctx.get("current_step") or "")[:240],
                },
            )
            try:
                obs = await original_eye_observe(self, domain, context=context, source=source)
                finished_at = datetime.now(UTC)
                _diag_write(
                    "eye",
                    {
                        "kind": "eye_observe_exit",
                        "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3),
                        "observation_id": str(getattr(obs, "observation_id", "") or ""),
                        "state": _enum_text(getattr(obs, "state", "")),
                        "page_type": str(getattr(obs, "page_type", "") or ""),
                        "page_url": str(getattr(obs, "page_url", "") or "")[:240],
                        "elements_count": len(getattr(obs, "elements", []) or []),
                        "blockers_count": len(getattr(obs, "blockers", []) or []),
                        "has_captcha": bool(getattr(obs, "has_captcha", False)),
                        "policy_decision": str(getattr(obs, "policy_decision", "") or ""),
                        "policy_reason_code": str(getattr(obs, "policy_reason_code", "") or ""),
                    },
                )
                return obs
            except asyncio.CancelledError:
                finished_at = datetime.now(UTC)
                _diag_write("eye", {"kind": "eye_observe_cancelled", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3)})
                raise
            except Exception as exc:  # noqa: BLE001
                finished_at = datetime.now(UTC)
                _diag_write("eye", {"kind": "eye_observe_error", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "error": str(exc)})
                raise

        async def _vlm_analyze_diag(self, screenshot, context=None):  # type: ignore[no-untyped-def]
            started_at = datetime.now(UTC)
            meta = getattr(screenshot, "metadata", {}) if screenshot is not None else {}
            _diag_write(
                "eye",
                {
                    "kind": "vlm_analyze_enter",
                    "screenshot_ref": str(getattr(screenshot, "ref", "") or ""),
                    "screenshot_url": str((meta or {}).get("url") or "")[:240] if isinstance(meta, dict) else "",
                    "context_goal_excerpt": str((context or {}).get("goal") or "")[:240] if isinstance(context, dict) else "",
                    "context_step": str((context or {}).get("current_step") or "")[:240] if isinstance(context, dict) else "",
                },
            )
            try:
                result = await original_vlm_analyze(self, screenshot, context=context)
                finished_at = datetime.now(UTC)
                elements = (result or {}).get("elements") if isinstance(result, dict) else []
                blockers = (result or {}).get("blockers") if isinstance(result, dict) else []
                _diag_write(
                    "eye",
                    {
                        "kind": "vlm_analyze_exit",
                        "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3),
                        "page_type": str((result or {}).get("page_type") or "") if isinstance(result, dict) else "",
                        "state": str((result or {}).get("state") or "") if isinstance(result, dict) else "",
                        "elements_count": len(elements) if isinstance(elements, list) else 0,
                        "blockers_count": len(blockers) if isinstance(blockers, list) else 0,
                        "error": str((result or {}).get("error") or "")[:300] if isinstance(result, dict) else "",
                    },
                )
                return result
            except asyncio.CancelledError:
                finished_at = datetime.now(UTC)
                _diag_write("eye", {"kind": "vlm_analyze_cancelled", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3)})
                raise
            except Exception as exc:  # noqa: BLE001
                finished_at = datetime.now(UTC)
                _diag_write("eye", {"kind": "vlm_analyze_error", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "error": str(exc)})
                raise

        Eye.observe = _eye_observe_diag  # type: ignore[assignment]
        VLMAnalyzer.analyze = _vlm_analyze_diag  # type: ignore[assignment]

        original_learning_funcs = {
            "retrieve_cross_session_lessons": learning_lessons.retrieve_cross_session_lessons,
            "append_runtime_lesson": learning_lessons.append_runtime_lesson,
            "append_learning_event": learning_lessons.append_learning_event,
            "verify_learning_pipeline": learning_lessons.verify_learning_pipeline,
        }

        async def _retrieve_lessons_diag(*, goal, user_id, max_items=6):  # type: ignore[no-untyped-def]
            _diag_write("learning", {"kind": "retrieve_cross_session_lessons_enter", "goal_excerpt": str(goal or "")[:240], "user_id": str(user_id or ""), "max_items": int(max_items or 0)})
            started_at = datetime.now(UTC)
            try:
                out = await original_learning_funcs["retrieve_cross_session_lessons"](goal=goal, user_id=user_id, max_items=max_items)
                finished_at = datetime.now(UTC)
                counts = out.get("counts") if isinstance(out, dict) else {}
                lessons = out.get("lessons") if isinstance(out, dict) else []
                _diag_write(
                    "learning",
                    {
                        "kind": "retrieve_cross_session_lessons_exit",
                        "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3),
                        "lesson_count": len(lessons) if isinstance(lessons, list) else 0,
                        "counts": _safe_json_value(counts if isinstance(counts, dict) else {}),
                        "lesson_ids": [str(item.get("lesson_id") or "") for item in (lessons[:6] if isinstance(lessons, list) else []) if isinstance(item, dict)],
                    },
                )
                return out
            except Exception as exc:  # noqa: BLE001
                finished_at = datetime.now(UTC)
                _diag_write("learning", {"kind": "retrieve_cross_session_lessons_error", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "error": str(exc)})
                raise

        async def _append_runtime_lesson_diag(*, user_id, lesson, path=None, ttl_seconds=7 * 24 * 60 * 60):  # type: ignore[no-untyped-def]
            _diag_write("learning", {"kind": "append_runtime_lesson_enter", "user_id": str(user_id or ""), "lesson_preview": _safe_json_value(lesson if isinstance(lesson, dict) else {"raw": str(lesson)}), "path": str(path) if path else ""})
            started_at = datetime.now(UTC)
            out = await original_learning_funcs["append_runtime_lesson"](user_id=user_id, lesson=lesson, path=path, ttl_seconds=ttl_seconds)
            finished_at = datetime.now(UTC)
            _diag_write(
                "learning",
                {
                    "kind": "append_runtime_lesson_exit",
                    "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3),
                    "lesson_id": str((out or {}).get("lesson_id") or "") if isinstance(out, dict) else "",
                    "error_signature": str((out or {}).get("error_signature") or "")[:240] if isinstance(out, dict) else "",
                    "failed_capability": str((out or {}).get("failed_capability") or "")[:120] if isinstance(out, dict) else "",
                },
            )
            return out

        def _append_learning_event_diag(*, path, payload):  # type: ignore[no-untyped-def]
            preview = payload if isinstance(payload, dict) else {"raw": str(payload)}
            _diag_write("learning", {"kind": "append_learning_event", "path": str(path), "payload_type": str(preview.get("type") or ""), "payload_keys": sorted(str(k) for k in preview.keys())[:40], "payload_preview": _safe_json_value(preview)})
            return original_learning_funcs["append_learning_event"](path=path, payload=payload)

        async def _verify_learning_pipeline_diag(*, session_id, trace_id, learning_log_path, goal=None, user_id=None, last_error=None):  # type: ignore[no-untyped-def]
            _diag_write("learning", {"kind": "verify_learning_pipeline_enter", "session_id": str(session_id or ""), "trace_id": str(trace_id or ""), "goal_excerpt": str(goal or "")[:240], "user_id": str(user_id or ""), "last_error": str(last_error or "")[:240]})
            started_at = datetime.now(UTC)
            try:
                out = await original_learning_funcs["verify_learning_pipeline"](session_id=session_id, trace_id=trace_id, learning_log_path=learning_log_path, goal=goal, user_id=user_id, last_error=last_error)
                finished_at = datetime.now(UTC)
                _diag_write("learning", {"kind": "verify_learning_pipeline_exit", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "details": _safe_json_value(out if isinstance(out, dict) else {"raw": str(out)})})
                return out
            except Exception as exc:  # noqa: BLE001
                finished_at = datetime.now(UTC)
                _diag_write("learning", {"kind": "verify_learning_pipeline_error", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "error": str(exc)})
                raise

        learning_lessons.retrieve_cross_session_lessons = _retrieve_lessons_diag  # type: ignore[assignment]
        learning_lessons.append_runtime_lesson = _append_runtime_lesson_diag  # type: ignore[assignment]
        learning_lessons.append_learning_event = _append_learning_event_diag  # type: ignore[assignment]
        learning_lessons.verify_learning_pipeline = _verify_learning_pipeline_diag  # type: ignore[assignment]

        async def _teacher_analyzer_diag(self, trace_id, task_description=None):  # type: ignore[no-untyped-def]
            _diag_write("teacher_judge", {"kind": "teacher_analyzer_analyze_trace_enter", "trace_id": str(trace_id or ""), "task_description_excerpt": str(task_description or "")[:240]})
            started_at = datetime.now(UTC)
            out = await original_teacher_analyzer_analyze(self, trace_id, task_description)
            finished_at = datetime.now(UTC)
            _diag_write("teacher_judge", {"kind": "teacher_analyzer_analyze_trace_exit", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "result_preview": _safe_json_value(out)})
            return out

        async def _teacher_client_diag(self, trace, task_description=None):  # type: ignore[no-untyped-def]
            _diag_write("teacher_judge", {"kind": "teacher_client_analyze_trace_enter", "trace_id": str(getattr(trace, 'trace_id', '') or ""), "task_description_excerpt": str(task_description or "")[:240]})
            started_at = datetime.now(UTC)
            out = await original_teacher_client_analyze(self, trace, task_description)
            finished_at = datetime.now(UTC)
            _diag_write("teacher_judge", {"kind": "teacher_client_analyze_trace_exit", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "verdict": str(getattr(out, 'verdict', '') or ""), "confidence": str(getattr(out, 'confidence', '') or "")})
            return out

        async def _tj_pipeline_diag(self, *a, **kw):  # type: ignore[no-untyped-def]
            identity = kw.get("identity")
            _diag_write("teacher_judge", {"kind": "teacher_judge_pipeline_enter", "run_id": str(getattr(identity, 'run_id', '') or ""), "step_id": str(getattr(identity, 'step_id', '') or ""), "trace_id": str(getattr(identity, 'trace_id', '') or "")})
            started_at = datetime.now(UTC)
            out = await original_tj_pipeline_run(self, *a, **kw)
            finished_at = datetime.now(UTC)
            _diag_write("teacher_judge", {"kind": "teacher_judge_pipeline_exit", "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3), "trigger_name": str(getattr(out, 'trigger_name', '') or ""), "judge_error": str(getattr(out, 'judge_error', '') or "")})
            return out

        async def _tj_produce_diag(self, *, topic, message, error_payload):  # type: ignore[no-untyped-def]
            _diag_write("teacher_judge", {"kind": "teacher_judge_producer_enter", "topic": str(topic or ""), "message_keys": sorted(str(k) for k in (message or {}).keys())[:50] if isinstance(message, dict) else [], "error_payload": _safe_json_value(error_payload if isinstance(error_payload, dict) else {"raw": str(error_payload)})})
            produced = await original_tj_produce(self, topic=topic, message=message, error_payload=error_payload)
            _diag_write("teacher_judge", {"kind": "teacher_judge_producer_exit", "topic": str(topic or ""), "produced": bool(produced), "event_key": str((message or {}).get('event_key') or '') if isinstance(message, dict) else ""})
            return produced

        async def _event_emit_diag(event_type, payload, metadata=None):  # type: ignore[no-untyped-def]
            event_name = str(getattr(event_type, "value", event_type) or "")
            if event_name.startswith(("eye.", "learning.", "human.", "hitl.", "session.", "agent.error")):
                _diag_write(
                    "events",
                    {
                        "kind": "event_emit",
                        "event_type": event_name,
                        "context": _safe_json_value(EventEmitter.get_context()),
                        "payload_preview": _safe_json_value(payload if isinstance(payload, dict) else {"raw": str(payload)}),
                        "metadata_preview": _safe_json_value(metadata if isinstance(metadata, dict) else {}),
                    },
                )
            return await original_event_emit(event_type, payload, metadata)

        TeacherAnalyzer.analyze_trace = _teacher_analyzer_diag  # type: ignore[assignment]
        TeacherClient.analyze_trace = _teacher_client_diag  # type: ignore[assignment]
        TeacherJudgeMiniPipeline.run_high_impact = _tj_pipeline_diag  # type: ignore[assignment]
        TeacherJudgeKafkaProducer.produce = _tj_produce_diag  # type: ignore[assignment]
        EventEmitter.emit = staticmethod(_event_emit_diag)  # type: ignore[assignment]
        _diag_write("brain", {"kind": "diagnostics_enabled", "paths": {k: str(v) for k, v in diag_paths.items()}, "scope": "phase7_scenario2_harness_monkeypatches"})

    if bool(args.allow_policy_web_agent):
        current_tools = [str(item).strip() for item in (get_settings().policy_wall.allowlist.tools or []) if str(item).strip()]
        normalized_tools = {tool.lower() for tool in current_tools}
        merged_tools = list(current_tools)
        if "web.agent" not in normalized_tools:
            merged_tools.append("web.agent")
        os.environ["POLICY_WALL_ALLOWLIST_TOOLS"] = ",".join(merged_tools)
        get_settings.cache_clear()
        with suppress(Exception):
            get_policy_wall_engine().config = get_settings().policy_wall
        policy_tool_override_meta = {
            "enabled": True,
            "reason": "phase7_scenario2_test_unblock_web_agent_unknown_tool",
            "env_var": "POLICY_WALL_ALLOWLIST_TOOLS",
            "original_env_present": policy_tools_env_original is not None,
            "original_env_value": policy_tools_env_original,
            "effective_tools": merged_tools,
            "added_tools": [tool for tool in ["web.agent"] if tool.lower() not in normalized_tools],
            "applied_at": datetime.now(UTC).isoformat(),
        }
        write_json(runtime_dir / "scenario2_policy_wall_tool_override.json", policy_tool_override_meta)

    async def _persist_wrapper(*, session_id: str, goal: str, domain: str, final_state: dict[str, Any], rows: list[dict[str, str]]) -> dict[str, Any]:
        nonlocal captured_final_state
        try:
            captured_final_state = json.loads(
                json.dumps(serialize_state(final_state), ensure_ascii=False, default=str),
            )
        except Exception:
            captured_final_state = {"serialize_error": True, "raw_keys": list(final_state.keys()) if isinstance(final_state, dict) else []}
        out = await original_persist(
            session_id=session_id,
            goal=goal,
            domain=domain,
            final_state=final_state,
            rows=rows,
        )
        return out

    rw._persist_brain_state_snapshot = _persist_wrapper  # type: ignore[assignment]

    if bool(args.auto_approve_judge):

        async def _execute_with_test_human_approvals(call):  # type: ignore[no-untyped-def]
            metadata = dict(getattr(getattr(call, "context", None), "metadata", {}) or {})
            changed = False
            injected_flags: dict[str, bool] = {}

            if not bool(metadata.get("judge_approved", False)):
                metadata["judge_approved"] = True
                injected_flags["judge_approved"] = True
                changed = True

            # Pair phase2 approval with judge approval for trust/high-risk gates in this test harness.
            if not bool(metadata.get("phase2_approved", False)):
                metadata["phase2_approved"] = True
                injected_flags["phase2_approved"] = True
                changed = True

            if changed:
                metadata["test_human_approval_injected"] = True
                metadata["test_human_approval_source"] = "phase7_scenario2_harness"
                call.context.metadata = metadata
                injected_human_approvals.append(
                    {
                        "ts": datetime.now(UTC).isoformat(),
                        "call_id": str(getattr(call, "call_id", "") or ""),
                        "capability": str(getattr(call, "capability", "") or ""),
                        "step_id": str(getattr(getattr(call, "context", None), "step_id", "") or ""),
                        "session_id": str(getattr(getattr(call, "context", None), "session_id", "") or ""),
                        "injected_flags": injected_flags,
                    },
                )
                LOGGER.info(
                    "Phase-07 test harness injected human approvals",
                    extra={
                        "call_id": str(getattr(call, "call_id", "") or ""),
                        "capability": str(getattr(call, "capability", "") or ""),
                        "step_id": str(getattr(getattr(call, "context", None), "step_id", "") or ""),
                        "flags": injected_flags,
                    },
                )
                _diag_write(
                    "teacher_judge",
                    {
                        "kind": "judge_auto_approval_injected",
                        "call_id": str(getattr(call, "call_id", "") or ""),
                        "capability": str(getattr(call, "capability", "") or ""),
                        "step_id": str(getattr(getattr(call, "context", None), "step_id", "") or ""),
                        "session_id": str(getattr(getattr(call, "context", None), "session_id", "") or ""),
                        "flags": injected_flags,
                    },
                )

            started_at = datetime.now(UTC)
            try:
                result = await original_hand_execute(call)
            except Exception as exc:  # noqa: BLE001
                _diag_write(
                    "brain",
                    {
                        "kind": "hand_execute_error",
                        "call_id": str(getattr(call, "call_id", "") or ""),
                        "capability": str(getattr(call, "capability", "") or ""),
                        "step_id": str(getattr(getattr(call, "context", None), "step_id", "") or ""),
                        "metadata": _safe_json_value(dict(getattr(getattr(call, "context", None), "metadata", {}) or {})),
                        "error": str(exc),
                    },
                )
                raise

            finished_at = datetime.now(UTC)
            result_data = getattr(result, "data", None)
            _diag_write(
                "brain",
                {
                    "kind": "hand_execute_exit",
                    "call_id": str(getattr(call, "call_id", "") or ""),
                    "capability": str(getattr(call, "capability", "") or ""),
                    "step_id": str(getattr(getattr(call, "context", None), "step_id", "") or ""),
                    "duration_ms": round((finished_at - started_at).total_seconds() * 1000, 3),
                    "success": bool(getattr(result, "success", False)),
                    "error": str(getattr(result, "error", "") or "")[:300],
                    "metadata": _safe_json_value(dict(getattr(getattr(call, "context", None), "metadata", {}) or {})),
                    "result_data_preview": _safe_json_value(result_data if isinstance(result_data, dict) else {"type": type(result_data).__name__}),
                },
            )
            return result

        hand_executor.execute = _execute_with_test_human_approvals  # type: ignore[assignment]

    if bool(args.allow_safe_automation_web_agent):

        def _evaluate_with_test_safe_web_agent(*, capability: str, parameters: dict[str, Any], metadata: dict[str, Any], runtime_url: str | None = None):  # type: ignore[no-untyped-def]
            decision = original_safety_matrix_evaluate(
                capability=capability,
                parameters=parameters,
                metadata=metadata,
                runtime_url=runtime_url,
            )
            error_text = str(getattr(decision, "reason", "") or "").lower()
            if (
                capability == "web.agent"
                and not bool(getattr(decision, "allowed", False))
                and "safe automation context" in error_text
            ):
                override_decision = SafetyDecision(
                    allowed=True,
                    require_human=False,
                    reason="",
                    reason_code=None,
                    side_effect_level=getattr(decision, "side_effect_level", "submit") or "submit",
                    two_phase_required=bool(getattr(decision, "two_phase_required", True)),
                )
                event = {
                    "ts": datetime.now(UTC).isoformat(),
                    "capability": capability,
                    "runtime_url": str(runtime_url or ""),
                    "reason_before": getattr(decision, "reason", ""),
                    "reason_code_before": getattr(decision, "reason_code", None),
                    "side_effect_level": getattr(decision, "side_effect_level", None),
                    "two_phase_required": bool(getattr(decision, "two_phase_required", False)),
                    "override_reason": "phase7_scenario2_test_unblock_safe_automation_context_for_web_agent",
                }
                safety_matrix_override_events.append(event)
                LOGGER.info("Phase-07 test harness bypassed safety matrix for web.agent safe automation context")
                return override_decision
            return decision

        hand_executor._safety_matrix.evaluate = _evaluate_with_test_safe_web_agent  # type: ignore[assignment]

    if bool(args.allow_bridge_web_agent_disabled) and browser_adapter is not None and original_browser_execute_capability is not None:
        bridge_reentrant = False

        async def _run_test_web_agent_bridge(params: dict[str, Any], context):  # type: ignore[no-untyped-def]
            nonlocal bridge_reentrant
            instruction = str((params or {}).get("instruction") or "").strip()
            current_url = ""
            page = browser_adapter.page
            if page is not None:
                current_url = str(getattr(page, "url", "") or "")
            bridge_record: dict[str, Any] = {
                "ts": datetime.now(UTC).isoformat(),
                "instruction_excerpt": instruction[:400],
                "current_url_before": current_url,
                "steps": [],
                "rows_found": 0,
                "selection_diagnostics": {},
            }
            web_agent_bridge_events.append(bridge_record)

            rows: list[dict[str, str]] = []
            try:
                query = ""
                with suppress(Exception):
                    query = str(browser_adapter._derive_query_from_instruction(instruction) or "").strip()  # type: ignore[attr-defined]
                bridge_record["derived_query"] = query

                # Try visible site search first on current page.
                if query:
                    try:
                        search_ok, search_meta = await browser_adapter._run_search_query(query)  # type: ignore[attr-defined]
                    except Exception as exc:  # noqa: BLE001
                        search_ok, search_meta = False, {"error": str(exc), "url": current_url}
                    bridge_record["steps"].append(
                        {
                            "action": "search_query",
                            "success": bool(search_ok),
                            "meta": search_meta,
                        },
                    )
                    with suppress(Exception):
                        await original_browser_execute_capability(  # type: ignore[misc]
                            Capability.WEB_WAIT,
                            {"timeout": 1800},
                            context,
                        )

                page = browser_adapter.page
                readiness_search = await _capture_page_readiness_probe(page, stage="after_search_before_snapshot")
                snapshot = await rw._capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
                snapshot_signals = _snapshot_capture_signals(snapshot if isinstance(snapshot, dict) else {}, target_query=query or TARGET_PRODUCT)
                bridge_record["steps"].append(
                    {
                        "action": "snapshot_after_search",
                        "success": not bool(snapshot.get("error")),
                        "error": str(snapshot.get("error") or ""),
                        "url": str(snapshot.get("url") or ""),
                        "title": str(snapshot.get("title") or "")[:240],
                        "readiness_probe": _safe_json_value(readiness_search),
                        "capture_signals": _safe_json_value(snapshot_signals),
                    },
                )
                if not snapshot.get("error"):
                    snapshot_rows = await rw._extract_offers_from_snapshot_with_llm(
                        snapshot=snapshot,
                        instruction=instruction or DIGIKALA_PROMPT,
                        product_name=TARGET_PRODUCT,
                    )
                    rows = rw._merge_offer_rows(rows, snapshot_rows)
                    bridge_record["steps"].append(
                        {
                            "action": "extract_snapshot_rows",
                            "success": True,
                            "rows_found": len(snapshot_rows),
                            "total_rows": len(rows),
                        },
                    )

                # If no rows yet, try best candidate product link and extract again.
                if not rows and isinstance(snapshot, dict) and not snapshot.get("error"):
                    links_raw = snapshot.get("links")
                    links = [item for item in links_raw if isinstance(item, dict)] if isinstance(links_raw, list) else []
                    current_host = ""
                    snap_url = str(snapshot.get("url") or "")
                    with suppress(Exception):
                        current_host = (urlparse(snap_url).netloc or "").lower()
                    candidate_url = rw._pick_best_target_link(
                        TARGET_PRODUCT,
                        links,
                        current_host=current_host,
                    ) if links else ""
                    selection_diag = _candidate_selection_diagnostics(
                        target_query=TARGET_PRODUCT,
                        links=links,
                        current_host=current_host,
                        selected_url=candidate_url,
                    ) if links else {
                        "links_count_input": 0,
                        "scored_count": 0,
                        "product_like_scored_count": 0,
                        "selected_url": "",
                        "selection_confidence": "none",
                        "top_candidates": [],
                    }
                    bridge_record["selection_diagnostics"] = selection_diag
                    bridge_record["candidate_url"] = candidate_url
                    bridge_record["steps"].append(
                        {
                            "action": "candidate_ranking_snapshot_links",
                            "success": bool(links),
                            "links_count": len(links),
                            "selected_url": candidate_url,
                            "selection_confidence": str(selection_diag.get("selection_confidence") or ""),
                            "selected_rank": int(selection_diag.get("selected_rank", -1) or -1),
                            "selected_score": selection_diag.get("selected_score"),
                            "score_gap_top1_top2": selection_diag.get("score_gap_top1_top2"),
                            "top_candidates": _safe_json_value(selection_diag.get("top_candidates") or [], limit=220),
                        },
                    )
                    if candidate_url:
                        nav_result = await original_browser_execute_capability(  # type: ignore[misc]
                            Capability.WEB_NAVIGATE,
                            {"url": candidate_url, "timeout": 90_000, "wait_until": "domcontentloaded"},
                            context,
                        )
                        bridge_record["steps"].append(
                            {
                                "action": "navigate_candidate",
                                "success": bool(nav_result.success),
                                "error": str(nav_result.error or ""),
                                "url": str(((nav_result.data or {}).get("url") or "")),
                            },
                        )
                        with suppress(Exception):
                            await original_browser_execute_capability(  # type: ignore[misc]
                                Capability.WEB_WAIT,
                                {"timeout": 2500},
                                context,
                            )
                        page = browser_adapter.page
                        readiness_candidate = await _capture_page_readiness_probe(page, stage="after_candidate_nav_before_snapshot")
                        snapshot2 = await rw._capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
                        snapshot2_signals = _snapshot_capture_signals(snapshot2 if isinstance(snapshot2, dict) else {}, target_query=TARGET_PRODUCT)
                        bridge_record["steps"].append(
                            {
                                "action": "snapshot_after_candidate_nav",
                                "success": not bool(snapshot2.get("error")),
                                "error": str(snapshot2.get("error") or ""),
                                "url": str(snapshot2.get("url") or ""),
                                "title": str(snapshot2.get("title") or "")[:240],
                                "readiness_probe": _safe_json_value(readiness_candidate),
                                "capture_signals": _safe_json_value(snapshot2_signals),
                            },
                        )
                        if not snapshot2.get("error"):
                            rows2 = await rw._extract_offers_from_snapshot_with_llm(
                                snapshot=snapshot2,
                                instruction=instruction or DIGIKALA_PROMPT,
                                product_name=TARGET_PRODUCT,
                            )
                            rows = rw._merge_offer_rows(rows, rows2)
                            bridge_record["steps"].append(
                                {
                                    "action": "extract_snapshot_rows_after_candidate_nav",
                                    "success": True,
                                    "rows_found": len(rows2),
                                    "total_rows": len(rows),
                                },
                            )

                        # Probe seller surface (buttons/links/panels) if product page opened but rows still absent.
                        seller_probe_labels: list[str] = []
                        if isinstance(snapshot2, dict) and not snapshot2.get("error"):
                            actions2 = snapshot2.get("actions")
                            if isinstance(actions2, list):
                                for item in actions2[:120]:
                                    text = str(item or "").strip()
                                    if not text:
                                        continue
                                    lowered = text.casefold()
                                    if any(tok in lowered for tok in ("فروشنده", "seller", "خرید از", "عرضه", "مشاهده")):
                                        if text not in seller_probe_labels:
                                            seller_probe_labels.append(text)
                        for fixed in [
                            "فروشنده‌ها",
                            "فروشنده ها",
                            "همه فروشندگان",
                            "مشاهده همه فروشندگان",
                            "مشاهده فروشندگان",
                            "خرید از دیجی‌کالا",
                            "خرید از دیجی کالا",
                        ]:
                            if fixed not in seller_probe_labels:
                                seller_probe_labels.append(fixed)

                        if not rows:
                            for label in seller_probe_labels[:8]:
                                click_res = await original_browser_execute_capability(  # type: ignore[misc]
                                    Capability.WEB_CLICK,
                                    {"text": label, "timeout": 3500},
                                    context,
                                )
                                bridge_record["steps"].append(
                                    {
                                        "action": "seller_surface_click_probe",
                                        "label": label,
                                        "success": bool(click_res.success),
                                        "error": str(click_res.error or ""),
                                    },
                                )
                                if not click_res.success:
                                    continue
                                with suppress(Exception):
                                    await original_browser_execute_capability(  # type: ignore[misc]
                                        Capability.WEB_WAIT,
                                        {"timeout": 2000},
                                        context,
                                    )
                                page = browser_adapter.page
                                readiness_probe_click = await _capture_page_readiness_probe(page, stage=f"after_seller_probe_click:{label[:40]}")
                                snap_probe = await rw._capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
                                snap_probe_signals = _snapshot_capture_signals(snap_probe if isinstance(snap_probe, dict) else {}, target_query=TARGET_PRODUCT)
                                bridge_record["steps"].append(
                                    {
                                        "action": "snapshot_after_seller_probe_click",
                                        "label": label,
                                        "success": not bool(snap_probe.get("error")),
                                        "error": str(snap_probe.get("error") or ""),
                                        "url": str(snap_probe.get("url") or ""),
                                        "title": str(snap_probe.get("title") or "")[:240],
                                        "readiness_probe": _safe_json_value(readiness_probe_click),
                                        "capture_signals": _safe_json_value(snap_probe_signals),
                                    },
                                )
                                if snap_probe.get("error"):
                                    continue
                                probe_rows = await rw._extract_offers_from_snapshot_with_llm(
                                    snapshot=snap_probe,
                                    instruction=instruction or DIGIKALA_PROMPT,
                                    product_name=TARGET_PRODUCT,
                                )
                                rows = rw._merge_offer_rows(rows, probe_rows)
                                bridge_record["steps"].append(
                                    {
                                        "action": "extract_rows_after_seller_probe_click",
                                        "label": label,
                                        "success": True,
                                        "rows_found": len(probe_rows),
                                        "total_rows": len(rows),
                                    },
                                )
                                if rows:
                                    break

                        if not rows:
                            for scroll_index in range(1, 3):
                                scroll_res = await original_browser_execute_capability(  # type: ignore[misc]
                                    Capability.WEB_SCROLL,
                                    {"direction": "down", "amount": 1400},
                                    context,
                                )
                                bridge_record["steps"].append(
                                    {
                                        "action": "seller_surface_scroll_probe",
                                        "index": scroll_index,
                                        "success": bool(scroll_res.success),
                                        "error": str(scroll_res.error or ""),
                                    },
                                )
                                with suppress(Exception):
                                    await original_browser_execute_capability(  # type: ignore[misc]
                                        Capability.WEB_WAIT,
                                        {"timeout": 1500},
                                        context,
                                    )
                                page = browser_adapter.page
                                readiness_scroll = await _capture_page_readiness_probe(page, stage=f"after_scroll_probe:{scroll_index}")
                                snap_scroll = await rw._capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
                                snap_scroll_signals = _snapshot_capture_signals(snap_scroll if isinstance(snap_scroll, dict) else {}, target_query=TARGET_PRODUCT)
                                bridge_record["steps"].append(
                                    {
                                        "action": "snapshot_after_scroll_probe",
                                        "index": scroll_index,
                                        "success": not bool(snap_scroll.get("error")),
                                        "error": str(snap_scroll.get("error") or ""),
                                        "url": str(snap_scroll.get("url") or ""),
                                        "readiness_probe": _safe_json_value(readiness_scroll),
                                        "capture_signals": _safe_json_value(snap_scroll_signals),
                                    },
                                )
                                if snap_scroll.get("error"):
                                    continue
                                scroll_rows = await rw._extract_offers_from_snapshot_with_llm(
                                    snapshot=snap_scroll,
                                    instruction=instruction or DIGIKALA_PROMPT,
                                    product_name=TARGET_PRODUCT,
                                )
                                rows = rw._merge_offer_rows(rows, scroll_rows)
                                bridge_record["steps"].append(
                                    {
                                        "action": "extract_rows_after_scroll_probe",
                                        "index": scroll_index,
                                        "success": True,
                                        "rows_found": len(scroll_rows),
                                        "total_rows": len(rows),
                                    },
                                )
                                if rows:
                                    break

                final_page = browser_adapter.page
                final_url = str(getattr(final_page, "url", "") or "") if final_page is not None else ""
                bridge_record["current_url_after"] = final_url
                bridge_record["rows_found"] = len(rows)
                failure_classification = _classify_bridge_failure(bridge_record=bridge_record, rows=rows)
                bridge_record["failure_classification"] = failure_classification
                selection_diag = bridge_record.get("selection_diagnostics") if isinstance(bridge_record.get("selection_diagnostics"), dict) else {}
                payload = {
                    "action_type": "phase7_test_web_agent_bridge",
                    "success": bool(rows),
                    "reason": "phase7_scenario2_test_bridge_for_hand_web_agent_disabled",
                    "history": bridge_record.get("steps", []),
                    "offers": rows,
                    "final_result": {"offers": rows},
                    "result": {"offers": rows},
                    "current_url": final_url,
                    "bridge_meta": {
                        "bridge_enabled": True,
                        "derived_query": bridge_record.get("derived_query", ""),
                        "candidate_url": bridge_record.get("candidate_url", ""),
                        "selection_confidence": str(selection_diag.get("selection_confidence") or ""),
                        "selected_rank": int(selection_diag.get("selected_rank", -1) or -1),
                        "selected_score": selection_diag.get("selected_score"),
                        "score_gap_top1_top2": selection_diag.get("score_gap_top1_top2"),
                        "candidate_scored_count": int(selection_diag.get("scored_count", 0) or 0),
                        "candidate_product_like_scored_count": int(selection_diag.get("product_like_scored_count", 0) or 0),
                        "candidate_topn": _safe_json_value(selection_diag.get("top_candidates") or [], limit=220),
                        "failure_classification": _safe_json_value(failure_classification),
                    },
                }
                compliance_fields = _build_bridge_contract_payload_fields(
                    runtime_dir=runtime_dir,
                    bridge_record=bridge_record,
                    rows=rows,
                    failure_classification=failure_classification,
                    context=context,
                    final_url=final_url,
                )
                payload.update(compliance_fields)
                bridge_record["qa_bridge_compliance"] = _safe_json_value(compliance_fields.get("qa_bridge_compliance"), limit=240)
                if rows:
                    return CapabilityResult.ok(payload)
                return CapabilityResult.fail("phase7_test_web_agent_bridge_no_rows", data=payload)
            except Exception as exc:  # noqa: BLE001
                bridge_record["exception"] = str(exc)
                payload = {
                    "action_type": "phase7_test_web_agent_bridge",
                    "success": False,
                    "error_code": "phase7_test_web_agent_bridge_exception",
                    "error": str(exc),
                    "history": bridge_record.get("steps", []),
                    "current_url": str(getattr(browser_adapter.page, "url", "") or "") if browser_adapter.page is not None else "",
                }
                try:
                    failure_classification = {"code": "bridge_exception", "reason": str(exc)}
                    compliance_fields = _build_bridge_contract_payload_fields(
                        runtime_dir=runtime_dir,
                        bridge_record=bridge_record,
                        rows=[],
                        failure_classification=failure_classification,
                        context=context,
                        final_url=str(payload.get("current_url") or ""),
                    )
                    payload.update(compliance_fields)
                    bridge_record["qa_bridge_compliance"] = _safe_json_value(compliance_fields.get("qa_bridge_compliance"), limit=240)
                except Exception as enrich_exc:  # noqa: BLE001
                    bridge_record.setdefault("qa_bridge_compliance_error", str(enrich_exc))
                return CapabilityResult.fail("phase7_test_web_agent_bridge_exception", data=payload)

        async def _execute_capability_with_web_agent_bridge(capability, parameters, context):  # type: ignore[no-untyped-def]
            nonlocal bridge_reentrant
            if capability == Capability.WEB_AGENT and not bridge_reentrant:
                bridge_reentrant = True
                try:
                    return await _run_test_web_agent_bridge(parameters, context)
                finally:
                    bridge_reentrant = False
            return await original_browser_execute_capability(capability, parameters, context)  # type: ignore[misc]

        browser_adapter._execute_capability = _execute_capability_with_web_agent_bridge  # type: ignore[assignment]

    started = datetime.now(UTC)
    try:
        result = await rw.run_scenario_2(runtime_dir)
        finished = datetime.now(UTC)
    finally:
        rw._persist_brain_state_snapshot = original_persist  # type: ignore[assignment]
        with suppress(Exception):
            if diagnostics_enabled:
                Eye.observe = original_eye_observe  # type: ignore[assignment]
                VLMAnalyzer.analyze = original_vlm_analyze  # type: ignore[assignment]
                if original_node_calls:
                    if "PlannerNode" in original_node_calls:
                        PlannerNode.__call__ = original_node_calls["PlannerNode"]  # type: ignore[assignment]
                    if "ObserverNode" in original_node_calls:
                        ObserverNode.__call__ = original_node_calls["ObserverNode"]  # type: ignore[assignment]
                    if "ReasonerNode" in original_node_calls:
                        ReasonerNode.__call__ = original_node_calls["ReasonerNode"]  # type: ignore[assignment]
                    if "ExecutorNode" in original_node_calls:
                        ExecutorNode.__call__ = original_node_calls["ExecutorNode"]  # type: ignore[assignment]
                    if "HITLNode" in original_node_calls:
                        HITLNode.__call__ = original_node_calls["HITLNode"]  # type: ignore[assignment]
                for name, fn in original_learning_funcs.items():
                    setattr(learning_lessons, name, fn)
                TeacherAnalyzer.analyze_trace = original_teacher_analyzer_analyze  # type: ignore[assignment]
                TeacherClient.analyze_trace = original_teacher_client_analyze  # type: ignore[assignment]
                TeacherJudgeMiniPipeline.run_high_impact = original_tj_pipeline_run  # type: ignore[assignment]
                TeacherJudgeKafkaProducer.produce = original_tj_produce  # type: ignore[assignment]
                EventEmitter.emit = staticmethod(original_event_emit)  # type: ignore[assignment]
        with suppress(Exception):
            hand_executor.execute = original_hand_execute  # type: ignore[assignment]
        with suppress(Exception):
            hand_executor._safety_matrix.evaluate = original_safety_matrix_evaluate  # type: ignore[assignment]
        with suppress(Exception):
            if browser_adapter is not None and original_browser_execute_capability is not None:
                browser_adapter._execute_capability = original_browser_execute_capability  # type: ignore[assignment]
        if bool(args.allow_policy_web_agent):
            if policy_tools_env_original is None:
                os.environ.pop("POLICY_WALL_ALLOWLIST_TOOLS", None)
            else:
                os.environ["POLICY_WALL_ALLOWLIST_TOOLS"] = policy_tools_env_original
            get_settings.cache_clear()
            with suppress(Exception):
                get_policy_wall_engine().config = get_settings().policy_wall

    raw_result_payload = asdict(result)
    raw_result_path = runtime_dir / "scenario2_raw_result.json"
    write_json(raw_result_path, raw_result_payload)

    # Copy/transform Excel to spec-exact Desktop artifact.
    output_file_raw = str((result.details or {}).get("output_file") or "").strip() if result.details else ""
    source_excel = Path(output_file_raw).resolve() if output_file_raw else Path("__missing__")
    rows_spec: list[dict[str, str]] = []
    source_excel_exists = bool(source_excel.exists())
    if source_excel_exists:
        rows_spec = _read_rows_from_source_excel(source_excel)

    desktop_excel = desktop / "Digikala.xlsx"
    spec_excel_meta = _write_spec_excel(desktop_excel, rows_spec)

    # Shadow fetch detail URL if ARIA extracted any.
    detail_url = ""
    for row in rows_spec:
        maybe = str(row.get("URL") or "").strip()
        if maybe:
            detail_url = maybe
            break
    shadow_detail = _shadow_fetch(detail_url, shadow_dir, "shadow_product_detail") if detail_url else {
        "label": "shadow_product_detail",
        "requested_url": "",
        "error": "detail_url_not_available",
    }

    # Persist captured final brain state for telemetry/react audits.
    final_state_path = runtime_dir / "scenario2_final_state_snapshot.json"
    write_json(final_state_path, captured_final_state or {})

    # Generate recommendation docx (LLM-backed if available).
    llm_prompt_path = runtime_dir / "recommendation_llm_prompt.json"
    llm_response_path = runtime_dir / "recommendation_llm_response.json"
    desktop_recom_docx = desktop / "recom.docx"
    recommendation_meta = await _generate_recommendation_docx(
        rows=rows_spec,
        target_product=TARGET_PRODUCT,
        out_path=desktop_recom_docx,
        llm_prompt_path=llm_prompt_path,
        llm_response_path=llm_response_path,
    )

    llm_tokens_recom = int(((recommendation_meta.get("llm") or {}).get("tokens_used") or 0))
    brain_tokens = 0
    if isinstance(captured_final_state, dict):
        try:
            brain_tokens = int(captured_final_state.get("llm_tokens_used", 0) or 0)
        except Exception:
            brain_tokens = 0

    execution_mode = "bridge_diagnostic" if bool(args.allow_bridge_web_agent_disabled) else "production_path_only"
    phase43_55_signal_summary = _phase43_55_runtime_signal_summary(captured_final_state if isinstance(captured_final_state, dict) else {})
    bridge_failure_codes: dict[str, int] = {}
    bridge_candidate_urls: list[str] = []
    bridge_selection_confidences: dict[str, int] = {}
    for item in web_agent_bridge_events:
        if not isinstance(item, dict):
            continue
        candidate_url = str(item.get("candidate_url") or "")
        if candidate_url and candidate_url not in bridge_candidate_urls:
            bridge_candidate_urls.append(candidate_url)
        fc = item.get("failure_classification") if isinstance(item.get("failure_classification"), dict) else {}
        code = str((fc or {}).get("code") or "")
        if code:
            bridge_failure_codes[code] = int(bridge_failure_codes.get(code, 0)) + 1
        sel = item.get("selection_diagnostics") if isinstance(item.get("selection_diagnostics"), dict) else {}
        conf = str((sel or {}).get("selection_confidence") or "")
        if conf:
            bridge_selection_confidences[conf] = int(bridge_selection_confidences.get(conf, 0)) + 1

    manifest = {
        "scenario": "phase7_scenario2_digikala",
        "execution_mode": execution_mode,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_seconds": round((finished - started).total_seconds(), 3),
        "target_product": TARGET_PRODUCT,
        "target_query": TARGET_QUERY,
        "search_url": search_url,
        "runtime_dir": str(runtime_dir),
        "shadow_dir": str(shadow_dir),
        "shadow_search": shadow_search,
        "shadow_detail": shadow_detail,
        "raw_result_path": str(raw_result_path),
        "raw_result": raw_result_payload,
        "final_state_snapshot_path": str(final_state_path),
        "source_excel": str(source_excel) if source_excel else "",
        "source_excel_exists": source_excel_exists,
        "desktop_digikala_excel": str(desktop_excel),
        "desktop_recom_docx": str(desktop_recom_docx),
        "spec_excel_meta": spec_excel_meta,
        "row_count_spec_excel": len(rows_spec),
        "recommendation_meta": recommendation_meta,
        "token_usage": {
            "brain_llm_tokens_used": brain_tokens,
            "recommendation_llm_tokens_used": llm_tokens_recom,
            "scenario_total_known_tokens": brain_tokens + llm_tokens_recom,
            "unknown_token_sources": [],
        },
        "test_overrides": {
            "auto_approve_judge": bool(args.auto_approve_judge),
            "paired_phase2_approval": bool(args.auto_approve_judge),
            "injected_human_approval_count": len(injected_human_approvals),
            "injected_human_approvals_path": str(runtime_dir / "scenario2_injected_human_approvals.json"),
            "allow_policy_web_agent": bool(args.allow_policy_web_agent),
            "policy_wall_tool_override_path": str(runtime_dir / "scenario2_policy_wall_tool_override.json"),
            "allow_safe_automation_web_agent": bool(args.allow_safe_automation_web_agent),
            "safety_matrix_override_events_path": str(runtime_dir / "scenario2_safety_matrix_overrides.json"),
            "safety_matrix_override_count": len(safety_matrix_override_events),
            "allow_bridge_web_agent_disabled": bool(args.allow_bridge_web_agent_disabled),
            "web_agent_bridge_events_path": str(runtime_dir / "scenario2_web_agent_bridge_overrides.json"),
            "web_agent_bridge_event_count": len(web_agent_bridge_events),
            "deep_diagnostics": bool(args.deep_diagnostics),
            "diagnostics_dir": str(diagnostics_dir),
        },
        "diagnostics": {
            "enabled": diagnostics_enabled,
            "files": {name: str(path) for name, path in diag_paths.items()},
            "record_counts": diag_counts,
            "category_counts": diag_category_counts,
            "patch_failures": diagnostics_patch_failures,
            "phase43_55_runtime_signal_summary": phase43_55_signal_summary,
            "teacher_judge_signal_summary": {
                "teacher_analyzer_calls": int(diag_category_counts.get("teacher_judge", {}).get("teacher_analyzer_analyze_trace_enter", 0)),
                "teacher_client_calls": int(diag_category_counts.get("teacher_judge", {}).get("teacher_client_analyze_trace_enter", 0)),
                "teacher_judge_pipeline_calls": int(diag_category_counts.get("teacher_judge", {}).get("teacher_judge_pipeline_enter", 0)),
                "teacher_judge_kafka_produce_calls": int(diag_category_counts.get("teacher_judge", {}).get("teacher_judge_producer_enter", 0)),
                "judge_auto_approval_injected": int(diag_category_counts.get("teacher_judge", {}).get("judge_auto_approval_injected", 0)),
            },
            "eye_signal_summary": {
                "eye_observe_enter": int(diag_category_counts.get("eye", {}).get("eye_observe_enter", 0)),
                "eye_observe_exit": int(diag_category_counts.get("eye", {}).get("eye_observe_exit", 0)),
                "eye_observe_cancelled": int(diag_category_counts.get("eye", {}).get("eye_observe_cancelled", 0)),
                "eye_observe_error": int(diag_category_counts.get("eye", {}).get("eye_observe_error", 0)),
                "vlm_analyze_enter": int(diag_category_counts.get("eye", {}).get("vlm_analyze_enter", 0)),
                "vlm_analyze_exit": int(diag_category_counts.get("eye", {}).get("vlm_analyze_exit", 0)),
                "vlm_analyze_cancelled": int(diag_category_counts.get("eye", {}).get("vlm_analyze_cancelled", 0)),
                "vlm_analyze_error": int(diag_category_counts.get("eye", {}).get("vlm_analyze_error", 0)),
            },
            "learning_signal_summary": {
                "retrieve_calls": int(diag_category_counts.get("learning", {}).get("retrieve_cross_session_lessons_enter", 0)),
                "append_runtime_lesson_calls": int(diag_category_counts.get("learning", {}).get("append_runtime_lesson_enter", 0)),
                "append_learning_event_calls": int(diag_category_counts.get("learning", {}).get("append_learning_event", 0)),
                "verify_learning_pipeline_calls": int(diag_category_counts.get("learning", {}).get("verify_learning_pipeline_enter", 0)),
            },
        },
        "bridge_diagnostic_summary": {
            "enabled": bool(args.allow_bridge_web_agent_disabled),
            "event_count": len(web_agent_bridge_events),
            "failure_classification_counts": bridge_failure_codes,
            "selection_confidence_counts": bridge_selection_confidences,
            "candidate_urls_seen": bridge_candidate_urls[:12],
        },
    }
    write_json(runtime_dir / "scenario2_injected_human_approvals.json", injected_human_approvals)
    write_json(runtime_dir / "scenario2_safety_matrix_overrides.json", safety_matrix_override_events)
    write_json(runtime_dir / "scenario2_web_agent_bridge_overrides.json", web_agent_bridge_events)
    write_json(runtime_dir / "scenario2_deep_diagnostics_index.json", manifest["diagnostics"])
    manifest_path = runtime_dir / "scenario2_manifest.json"
    write_json(manifest_path, manifest)
    print(json.dumps(manifest, ensure_ascii=True, indent=2))

    strict_success = (
        bool(result.passed)
        and source_excel_exists
        and spec_excel_meta.get("rows_written", 0) >= 1
        and Path(desktop_recom_docx).exists()
    )
    return 0 if strict_success else 1


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase-07 Scenario-02 (Digikala) via ARIA.")
    parser.add_argument(
        "--runtime-dir",
        default=str(PHASE_DIR / "artifacts" / "scenario-02-digikala" / "runtime"),
        help="Runtime output directory for raw ARIA outputs.",
    )
    parser.add_argument(
        "--shadow-dir",
        default=str(PHASE_DIR / "artifacts" / "scenario-02-digikala" / "shadow"),
        help="Directory for shadow fetch artifacts.",
    )
    parser.add_argument(
        "--auto-approve-judge",
        action="store_true",
        help="Test-scoped: inject judge+phase2 approvals into Hand call metadata to unblock trust/confirmation gates.",
    )
    parser.add_argument(
        "--allow-policy-web-agent",
        action="store_true",
        help="Test-scoped: extend policy wall tool allowlist via env override so `web.agent` is not treated as unknown tool.",
    )
    parser.add_argument(
        "--allow-safe-automation-web-agent",
        action="store_true",
        help="Test-scoped: bypass safety-matrix safe-automation-context rejection for `web.agent` to continue Phase-07 Scenario-02 audit.",
    )
    parser.add_argument(
        "--allow-bridge-web-agent-disabled",
        action="store_true",
        help="Test-scoped: route `web.agent` to a real Digikala search+snapshot extraction bridge on BrowserAdapter when Hand disables agentic browser loops.",
    )
    parser.add_argument(
        "--deep-diagnostics",
        action="store_true",
        help="Capture detailed Brain/Eye/Learning/Teacher-Judge/Event diagnostics JSONL files for root-cause audit.",
    )
    return parser.parse_args()


def main() -> int:
    return asyncio.run(_run(_parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
