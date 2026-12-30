"""Headless real-world scenario runner for Windows automation validation.

Scenarios:
1) Create a bilingual Persian/English story in a Word document.
2) Scrape Samsung phone prices from Digikala and export to Excel.
"""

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
from urllib.parse import urlparse
from uuid import uuid4

import openpyxl

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from aria.adapters.browser.adapter import BrowserAdapter
from aria.adapters.redis import get_state_store
from aria.config import get_settings
from aria.core.brain import get_brain
from aria.core.brain.state import serialize_state
from aria.core.hand.capability import Capability, CapabilityResult, ExecutionContext
from aria.core.llm import close_llm_client, get_llm_client
from aria.core.llm.base import Message, ModelRole
from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole
from aria.core.router.task_router import get_task_router
from aria.events.bus import close_event_bus
from aria.models.events import EventType
from aria.plugins.desktop.plugin import DesktopPlugin
from aria.utils.events import EventEmitter, event_context

LOGGER = logging.getLogger("windows_real_scenarios")
PERSIAN_RE = re.compile(r"[\u0600-\u06FF]")
ENGLISH_RE = re.compile(r"[A-Za-z]")
PRICE_MIN_VALUE = 10_000
PERSIAN_DIGIT_MAP = str.maketrans(
    {
        "\u06F0": "0",
        "\u06F1": "1",
        "\u06F2": "2",
        "\u06F3": "3",
        "\u06F4": "4",
        "\u06F5": "5",
        "\u06F6": "6",
        "\u06F7": "7",
        "\u06F8": "8",
        "\u06F9": "9",
        "\u0660": "0",
        "\u0661": "1",
        "\u0662": "2",
        "\u0663": "3",
        "\u0664": "4",
        "\u0665": "5",
        "\u0666": "6",
        "\u0667": "7",
        "\u0668": "8",
        "\u0669": "9",
    },
)
TARGET_DIGIKALA_PRODUCT = (
    "گوشی موبایل سامسونگ مدل Galaxy S25 Ultra دو سیم کارت ظرفیت 256 گیگابایت و رم 12 گیگابایت - پک ویتنام"
)
DIGIKALA_SCENARIO_EXACT_GOAL = (
    "لطفا برو توی سایت www.digikala.com و هرچی فروشنده برای گوشی گوشی موبایل سامسونگ مدل Galaxy S25 Ultra دو سیم کارت ظرفیت 256 گیگابایت و رم 12 گیگابایت - پک ویتنام هستش رو اسم و قیمتی که میفروشن رو بگیر و حتما ببین آیا تخفیف هم گذاشتن یا نه و اگه تخفیف داده بودن حتما قیمت بدون تخفیف و با تخفیف و درصد تخفیف رو هم بنویس و در یک فایل اکسل ذخیره کن توی دسکتاپ من"
)
PERSIAN_STORY_TOPIC = "قورباغه بازیگوش و مگس احمق"
LEARNING_FEEDBACK_PATH = PROJECT_ROOT / "data" / "llm" / "feedback" / "web_agentic_feedback.jsonl"


@dataclass
class ScenarioResult:
    name: str
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


@dataclass
class RunReport:
    generated_at: str
    output_dir: str
    scenario_1: ScenarioResult
    scenario_2: ScenarioResult

    @property
    def passed(self) -> bool:
        return self.scenario_1.passed and self.scenario_2.passed


def _default_output_dir() -> Path:
    desktop = Path.home() / "Desktop"
    return desktop / "WorkFinderScenarioOutputs"


def _configure_logging(log_path: Path) -> None:
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    log_path.parent.mkdir(parents=True, exist_ok=True)
    handlers = [
        logging.StreamHandler(),
        logging.FileHandler(log_path, encoding="utf-8"),
    ]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=handlers,
    )


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(serialized)
        handle.write("\n")


def _record_learning_event(
    *,
    output_dir: Path,
    scenario_name: str,
    instruction: str,
    success: bool,
    attempts: list[dict[str, Any]],
    rows: list[dict[str, str]],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "scenario": scenario_name,
        "instruction": instruction,
        "success": success,
        "attempt_count": len(attempts),
        "attempts": attempts,
        "row_count": len(rows),
        "rows": rows[:20],
        "extra": extra or {},
    }
    scenario_log = output_dir / "agent_learning_events.jsonl"
    _append_jsonl(scenario_log, payload)
    _append_jsonl(LEARNING_FEEDBACK_PATH, payload)
    return {
        "scenario_log": str(scenario_log),
        "feedback_dataset": str(LEARNING_FEEDBACK_PATH),
        "row_count": len(rows),
        "attempt_count": len(attempts),
    }


def _queue_qlora_feedback_run(dataset_path: Path) -> dict[str, Any]:
    if not dataset_path.exists():
        return {"queued": False, "reason": "dataset_missing"}
    try:
        pipeline = QLoRAPipeline()
        existing = [
            run for run in pipeline.list_runs()
            if run.role == QLoRARole.CODER
            and str(dataset_path) in run.dataset_paths
            and run.status in {"planned", "running", "failed"}
        ]
        if existing:
            run = existing[0]
            return {"queued": False, "reason": "existing_pending_run", "run_id": run.run_id}

        settings = get_settings()
        coder_model = settings.llm.ollama.models.coder or settings.llm.model_name
        run = pipeline.create_run(
            role=QLoRARole.CODER,
            base_model=coder_model,
            adapter_name="aria-web-agentic-coder",
            dataset_paths=[str(dataset_path)],
            priority=60,
        )
        return {
            "queued": True,
            "run_id": run.run_id,
            "role": run.role.value,
            "base_model": run.base_model,
            "dataset": str(dataset_path),
        }
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to queue QLoRA run", exc_info=exc)
        return {"queued": False, "reason": str(exc)}


def _status_text(value: Any) -> str:
    raw = str(getattr(value, "value", value) or "").strip().lower()
    return raw or "unknown"


def _record_to_dict(record: Any) -> dict[str, Any]:
    if isinstance(record, dict):
        return record
    if hasattr(record, "model_dump"):
        try:
            return dict(record.model_dump())
        except Exception:  # noqa: BLE001
            return {}
    return {}


def _extract_url_from_payload(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    for key in ("url", "page_url", "current_url", "link"):
        value = str(payload.get(key) or "").strip()
        if value:
            return value
    nested = payload.get("result")
    if isinstance(nested, dict):
        return _extract_url_from_payload(nested)
    return ""


def _collect_rows_from_payload(
    payload: Any,
    *,
    product_name: str,
    fallback_url: str = "",
) -> list[dict[str, str]]:
    raw_rows = _extract_offer_rows_from_payload(payload)
    return _normalize_offer_rows(
        raw_rows,
        product_name=product_name,
        fallback_url=fallback_url,
    )


def _extract_rows_from_brain_state(
    final_state: dict[str, Any],
    *,
    product_name: str,
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    rows: list[dict[str, str]] = []
    attempts: list[dict[str, Any]] = []

    history_raw = final_state.get("execution_history")
    history = history_raw if isinstance(history_raw, list) else []
    for index, item in enumerate(history, start=1):
        record = _record_to_dict(item)
        capability = str(record.get("capability") or "")
        success = bool(record.get("success"))
        error = str(record.get("error") or "")
        result = record.get("result")
        result_dict = result if isinstance(result, dict) else {}
        fallback_url = _extract_url_from_payload(result_dict)

        extracted = _collect_rows_from_payload(
            result_dict,
            product_name=product_name,
            fallback_url=fallback_url,
        )
        if not extracted:
            for key in ("final_result", "result", "data", "output"):
                nested = result_dict.get(key) if isinstance(result_dict, dict) else None
                nested_rows = _collect_rows_from_payload(
                    nested,
                    product_name=product_name,
                    fallback_url=fallback_url,
                )
                if nested_rows:
                    extracted = nested_rows
                    break

        rows = _merge_offer_rows(rows, extracted)
        attempts.append(
            {
                "attempt": index,
                "capability": capability,
                "success": success,
                "error": error,
                "row_gain": len(extracted),
                "total_rows": len(rows),
                "url": fallback_url,
                "duration_ms": record.get("duration_ms"),
            },
        )

    last_result = final_state.get("last_result")
    if isinstance(last_result, dict):
        fallback_url = _extract_url_from_payload(last_result)
        rows = _merge_offer_rows(
            rows,
            _collect_rows_from_payload(
                last_result,
                product_name=product_name,
                fallback_url=fallback_url,
            ),
        )

    return rows, attempts


async def _persist_brain_state_snapshot(
    *,
    session_id: str,
    goal: str,
    domain: str,
    final_state: dict[str, Any],
    rows: list[dict[str, str]],
) -> dict[str, Any]:
    try:
        store = await get_state_store()
        serialized_state = serialize_state(final_state)  # type: ignore[arg-type]
        # Ensure any residual non-JSON values are coerced safely.
        serialized_state = json.loads(
            json.dumps(serialized_state, ensure_ascii=False, default=str),
        )
        payload = {
            "status": _status_text(final_state.get("task_status")),
            "goal": goal,
            "domain": domain,
            "updated_at": datetime.now(UTC).isoformat(),
            "rows": rows[:20],
            "final_state": serialized_state,
        }
        await store.set_session_state(session_id, payload)
        return {"persisted": True}
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to persist brain final state", exc_info=exc)
        return {"persisted": False, "error": str(exc)}


async def _emit_learning_artifact_event(
    *,
    session_id: str,
    final_state: dict[str, Any],
    scenario_name: str,
    row_count: int,
    success: bool,
) -> dict[str, Any]:
    trace_id = str(final_state.get("trace_id") or uuid4())
    payload = {
        "scenario": scenario_name,
        "row_count": row_count,
        "success": success,
        "task_status": _status_text(final_state.get("task_status")),
        "error": str(final_state.get("error") or ""),
    }
    try:
        async with event_context(session_id=session_id, trace_id=trace_id):
            await EventEmitter.emit(EventType.LEARNING_ARTIFACT, payload)
        return {"emitted": True}
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Failed to emit learning artifact event", exc_info=exc)
        return {"emitted": False, "error": str(exc)}


def _extract_json_object(text: str) -> dict[str, Any] | None:
    start = text.find("{")
    end = text.rfind("}") + 1
    if start < 0 or end <= start:
        return None
    try:
        payload = json.loads(text[start:end])
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def _normalize_lines(value: Any) -> list[str]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value]
        return [item for item in items if item]
    if isinstance(value, str):
        items = [item.strip() for item in value.splitlines()]
        return [item for item in items if item]
    return []


def _sanitize_persian_line(text: str) -> str:
    cleaned = str(text or "").replace("\u200c", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _fallback_story_lines() -> tuple[list[str], list[str]]:
    persian = [
        "یک قورباغه بازیگوش کنار برکه زندگی می کرد.",
        "او هر روز روی برگ های خیس می پرید و آواز می خواند.",
        "یک مگس احمق همیشه دور سر قورباغه می چرخید.",
        "مگس فکر می کرد از همه باهوش تر است و نصیحت می کرد.",
        "قورباغه گفت اگر نزدیک آب نشوی بهتر است.",
        "مگس خندید و گفت من از تو سریع تر پرواز می کنم.",
        "باد شدیدی وزید و مگس را به سمت آب برد.",
        "قورباغه فوری پرید و با یک برگ او را نجات داد.",
        "مگس خجالت کشید و فهمید غرور بی جا خطرناک است.",
        "از آن روز هر دو با احترام کنار برکه دوست ماندند.",
    ]
    english = [
        "A playful frog lived beside a pond.",
        "Every day it jumped on wet leaves and sang.",
        "A foolish fly always buzzed around the frog.",
        "The fly thought it was the smartest and kept giving advice.",
        "The frog said it was safer to stay away from deep water.",
        "The fly laughed and said it could fly faster than anyone.",
        "A strong wind blew and pushed the fly toward the water.",
        "The frog leaped quickly and saved it with a leaf.",
        "The fly felt ashamed and learned that pride can be dangerous.",
        "From that day, they stayed friends by the pond with respect.",
    ]
    return persian, english


async def _generate_bilingual_story(topic: str) -> tuple[list[str], list[str], str]:
    prompt = (
        f"Create a coherent short story in Persian with EXACTLY 10 lines about '{topic}' and provide a faithful "
        "English translation line-by-line. Return JSON only with keys 'persian' and 'english', "
        "each containing an array of 10 strings. Persian lines MUST NOT contain zero-width non-joiner (نیم فاصله). "
        "Use normal spaces between words."
    )
    try:
        client = get_llm_client()
        response = await client.generate(
            messages=[Message(role="user", content=prompt)],
            role=ModelRole.BRAIN_PERSIAN,
            temperature=0.5,
            max_tokens=1200,
        )
        payload = _extract_json_object(response.content) or {}
        persian = _normalize_lines(payload.get("persian"))
        english = _normalize_lines(payload.get("english"))
        persian = [_sanitize_persian_line(item) for item in persian]
        if len(persian) >= 10 and len(english) >= 10:
            return persian[:10], english[:10], "llm"
        LOGGER.warning("LLM story response was incomplete; falling back to deterministic content")
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("LLM story generation failed; using fallback", exc_info=exc)
    persian, english = _fallback_story_lines()
    return persian, english, "fallback"


def _write_word_document(
    output_path: Path,
    persian_lines: list[str],
    english_lines: list[str],
) -> str:
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    body = [
        "Persian Story (10 lines)",
        *[f"{idx + 1}. {line}" for idx, line in enumerate(persian_lines)],
        "",
        "English Translation",
        *[f"{idx + 1}. {line}" for idx, line in enumerate(english_lines)],
    ]
    text = "\n".join(body)

    try:
        import win32com.client  # type: ignore[import-untyped]

        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        doc = word.Documents.Add()
        try:
            doc.Content.Text = text
            doc.SaveAs(str(output_path))
        finally:
            doc.Close(False)
            word.Quit()
        return "win32com"
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Word COM automation failed; falling back to python-docx", exc_info=exc)

    from docx import Document  # type: ignore[import-untyped]

    document = Document()
    document.add_heading("Persian Story (10 lines)", level=1)
    for idx, line in enumerate(persian_lines, start=1):
        document.add_paragraph(f"{idx}. {line}")
    document.add_heading("English Translation", level=1)
    for idx, line in enumerate(english_lines, start=1):
        document.add_paragraph(f"{idx}. {line}")
    document.save(output_path)
    return "python-docx"


def _verify_word_document(path: Path) -> dict[str, Any]:
    from docx import Document  # type: ignore[import-untyped]

    document = Document(path)
    text = "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)
    has_persian = bool(PERSIAN_RE.search(text))
    has_english = bool(ENGLISH_RE.search(text))
    return {
        "exists": path.exists(),
        "has_persian": has_persian,
        "has_english": has_english,
        "char_count": len(text),
    }


async def run_scenario_1(output_dir: Path) -> ScenarioResult:
    name = "scenario_1_word_bilingual_story"
    try:
        prompt = (
            "On my Windows machine, create a new Word document. Write a short story in Persian "
            f"(10 lines) about {PERSIAN_STORY_TOPIC}, then write its English translation underneath."
        )
        routed = await get_task_router().route(prompt)
        LOGGER.info("Scenario 1 routed", extra={"domain": routed.domain.value, "reason": routed.reason})

        persian_lines, english_lines, generator = await _generate_bilingual_story(PERSIAN_STORY_TOPIC)
        doc_path = output_dir / "word_bilingual_story.docx"
        writer = _write_word_document(doc_path, persian_lines, english_lines)
        verification = _verify_word_document(doc_path)

        passed = (
            verification["exists"]
            and verification["has_persian"]
            and verification["has_english"]
            and len(persian_lines) == 10
            and len(english_lines) == 10
            and all("\u200c" not in line for line in persian_lines)
        )
        return ScenarioResult(
            name=name,
            passed=passed,
            details={
                "output_file": str(doc_path),
                "topic": PERSIAN_STORY_TOPIC,
                "task_domain": routed.domain.value,
                "generator": generator,
                "document_writer": writer,
                "verification": verification,
            },
            error=None if passed else "Word scenario verification failed",
        )
    except Exception as exc:  # noqa: BLE001
        LOGGER.exception("Scenario 1 failed")
        return ScenarioResult(name=name, passed=False, error=str(exc))


def _is_samsung_name(text: str) -> bool:
    lowered = text.lower()
    return "samsung" in lowered or "\u0633\u0627\u0645\u0633\u0648\u0646\u06af" in text


def _normalize_price_text(text: str) -> str:
    normalized = text.translate(PERSIAN_DIGIT_MAP)
    normalized = normalized.replace("\u066C", ",").replace("\u060C", ",")
    return re.sub(r"\s+", " ", normalized).strip()


def _parse_price_value(value: str) -> int | None:
    normalized = _normalize_price_text(value)
    digits_only = re.sub(r"[^\d]", "", normalized)
    if not digits_only:
        return None
    try:
        parsed = int(digits_only)
    except ValueError:
        return None
    return parsed if parsed >= PRICE_MIN_VALUE else None


def _extract_price_candidate(text_blob: str) -> str:
    normalized = _normalize_price_text(text_blob)

    currency_matches = list(
        re.finditer(r"(\d[\d,\s]{3,})\s*(?:تومان|ریال)", normalized, flags=re.IGNORECASE),
    )
    currency_candidates: list[tuple[int, str]] = []
    for match in currency_matches:
        raw_number = re.sub(r"[^\d]", "", match.group(1))
        if not raw_number:
            continue
        try:
            value = int(raw_number)
        except ValueError:
            continue
        if value >= PRICE_MIN_VALUE:
            currency_candidates.append((value, f"{value:,}"))
    if currency_candidates:
        value, pretty = max(currency_candidates, key=lambda item: item[0])
        return pretty

    number_candidates: list[tuple[int, str]] = []
    for token in re.findall(r"\d[\d,]{2,}", normalized):
        raw_number = token.replace(",", "")
        try:
            value = int(raw_number)
        except ValueError:
            continue
        if value >= PRICE_MIN_VALUE:
            number_candidates.append((value, f"{value:,}"))

    if number_candidates:
        value, pretty = max(number_candidates, key=lambda item: item[0])
        return pretty
    return ""


def _extract_json_array(text: str) -> list[dict[str, Any]] | None:
    start = text.find("[")
    end = text.rfind("]") + 1
    if start < 0 or end <= start:
        return None
    try:
        payload = json.loads(text[start:end])
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, list):
        return None
    return [item for item in payload if isinstance(item, dict)]


def _extract_offer_rows_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        offers = payload.get("offers")
        if isinstance(offers, list):
            return [item for item in offers if isinstance(item, dict)]
        for key in ("final_result", "result", "output", "data"):
            nested = payload.get(key)
            rows = _extract_offer_rows_from_payload(nested)
            if rows:
                return rows
        return []
    if isinstance(payload, str):
        obj = _extract_json_object(payload)
        if isinstance(obj, dict):
            rows = _extract_offer_rows_from_payload(obj)
            if rows:
                return rows
        arr = _extract_json_array(payload)
        if arr:
            return arr
    return []


def _normalize_discount(value: Any) -> str:
    lowered = str(value or "").strip().lower()
    if lowered in {"true", "yes", "1", "discounted", "with_discount", "has_discount"}:
        return "yes"
    if lowered in {"false", "no", "0", "without_discount", "no_discount"}:
        return "no"
    return "unknown"


def _normalize_offer_rows(
    raw_rows: list[dict[str, Any]],
    *,
    product_name: str,
    fallback_url: str = "",
) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    seen: set[str] = set()
    for row in raw_rows:
        if not isinstance(row, dict):
            continue
        seller_name = str(
            row.get("seller_name")
            or row.get("seller")
            or row.get("vendor")
            or row.get("merchant")
            or "",
        ).strip()
        discount = _normalize_discount(
            row.get("discount")
            if "discount" in row
            else row.get("has_discount"),
        )
        with_discount = _extract_price_candidate(
            str(
                row.get("price_with_discount")
                or row.get("discounted_price")
                or row.get("sale_price")
                or row.get("price")
                or "",
            ),
        )
        without_discount = _extract_price_candidate(
            str(
                row.get("price_without_discount")
                or row.get("original_price")
                or row.get("list_price")
                or "",
            ),
        )
        if not with_discount and without_discount:
            with_discount = without_discount
        if not without_discount and discount == "no":
            without_discount = with_discount

        url = str(row.get("url") or row.get("link") or fallback_url).strip()
        if not seller_name:
            continue
        if not with_discount and not without_discount:
            continue

        key = f"{seller_name.casefold()}|{url.casefold()}|{with_discount}|{without_discount}"
        if key in seen:
            continue
        seen.add(key)
        normalized.append(
            {
                "name": product_name,
                "seller_name": seller_name,
                "discount": discount,
                "price_with_discount": with_discount,
                "price_without_discount": without_discount,
                "url": url,
            },
        )
    return normalized


async def _extract_offers_from_page_text_with_llm(
    *,
    page_text: str,
    current_url: str,
    product_name: str,
) -> list[dict[str, str]]:
    clipped_text = page_text[:18_000]
    prompt = (
        "You are extracting e-commerce seller offers from raw page text.\n"
        f"Target product: {product_name}\n"
        "Return JSON only in this format:\n"
        '{"offers":[{"seller_name":"...","discount":"yes|no|unknown","price_with_discount":"...",'
        '"price_without_discount":"...","url":"..."}]}\n'
        "Rules:\n"
        "- Include all seller offers you can find for this exact product.\n"
        "- Keep prices as readable numeric strings.\n"
        "- If discount status is unclear, use 'unknown'.\n"
        "- Do not include commentary.\n\n"
        "PAGE TEXT:\n"
        f"{clipped_text}"
    )
    try:
        response = await get_llm_client().generate(
            messages=[Message(role="user", content=prompt)],
            role=ModelRole.CODER,
            temperature=0.1,
            max_tokens=1600,
        )
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("LLM page-text extraction failed", exc_info=exc)
        return []

    payload = _extract_json_object(response.content) or {}
    rows = _extract_offer_rows_from_payload(payload)
    if not rows:
        rows = _extract_offer_rows_from_payload(response.content)
    return _normalize_offer_rows(rows, product_name=product_name, fallback_url=current_url)


def _tokenize_fa_en(text: str) -> set[str]:
    raw_tokens = re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", (text or "").lower())
    return {token for token in raw_tokens if len(token) >= 2}


def _strong_target_tokens(target_query: str) -> set[str]:
    tokens = _tokenize_fa_en(target_query)
    strong = {
        token
        for token in tokens
        if any(ch.isdigit() for ch in token) or len(token) >= 5
    }
    return strong


def _numeric_target_tokens(target_query: str) -> set[str]:
    return {
        token
        for token in _tokenize_fa_en(target_query)
        if any(ch.isdigit() for ch in token)
    }


def _target_overlap_metrics(target_query: str, candidate_text: str) -> tuple[int, int]:
    target_tokens = _tokenize_fa_en(target_query)
    candidate_tokens = _tokenize_fa_en(candidate_text)
    overlap = len(target_tokens & candidate_tokens)
    strong = _strong_target_tokens(target_query)
    strong_overlap = len(strong & candidate_tokens) if strong else 0
    return overlap, strong_overlap


def _is_url_relevant_to_target(url: str, target_query: str) -> bool:
    parsed = urlparse(str(url or ""))
    haystack = f"{parsed.path} {parsed.query}"
    overlap, strong_overlap = _target_overlap_metrics(target_query, haystack)
    strong = _strong_target_tokens(target_query)
    numeric = _numeric_target_tokens(target_query)
    candidate_tokens = _tokenize_fa_en(haystack)
    numeric_overlap = len(numeric & candidate_tokens) if numeric else 0
    min_strong = 1 if strong else 0
    min_numeric = 1 if numeric else 0
    return overlap >= 2 and strong_overlap >= min_strong and numeric_overlap >= min_numeric


async def _capture_page_snapshot(page: Any) -> dict[str, Any]:  # noqa: ANN401
    try:
        if hasattr(page, "is_closed") and page.is_closed():
            return {"error": "page_closed"}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"page_state_error:{exc}"}

    try:
        snapshot = await page.evaluate(
        """
() => {
  const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
  const links = Array.from(document.querySelectorAll('a[href]'))
    .slice(0, 1200)
    .map((a) => ({ href: a.href || '', text: normalize(a.textContent) }))
    .filter((item) => item.href);
  const actions = Array.from(
    document.querySelectorAll("button, [role='button'], input[type='button'], input[type='submit'], a[href]")
  )
    .slice(0, 200)
    .map((item) => normalize(item.textContent || item.value || ''))
    .filter((item) => item.length >= 2 && item.length <= 160);
  const inputs = Array.from(document.querySelectorAll('input, textarea, select'))
    .slice(0, 120)
    .map((item) => ({
      tag: (item.tagName || '').toLowerCase(),
      type: (item.type || '').toLowerCase(),
      name: item.name || '',
      placeholder: normalize(item.placeholder || ''),
      id: item.id || '',
    }));
  return {
    url: window.location.href,
    title: document.title || '',
    text: normalize(document.body ? document.body.innerText : '').slice(0, 15000),
    links,
    actions,
    inputs,
  };
}
        """,
        )
    except Exception as exc:  # noqa: BLE001
        return {"error": f"snapshot_failed:{exc}"}
    return snapshot if isinstance(snapshot, dict) else {"error": "snapshot_invalid"}


def _merge_offer_rows(
    base: list[dict[str, str]],
    incoming: list[dict[str, str]],
) -> list[dict[str, str]]:
    merged: dict[str, dict[str, str]] = {}
    for row in [*base, *incoming]:
        key = (
            f"{row.get('seller_name', '').casefold()}|"
            f"{row.get('url', '').casefold()}|"
            f"{row.get('price_with_discount', '')}|"
            f"{row.get('price_without_discount', '')}"
        )
        if key.strip("|"):
            merged[key] = row
    return list(merged.values())


def _pick_best_target_link(
    target_query: str,
    links: list[dict[str, str]],
    *,
    current_host: str,
) -> str:
    target_tokens = _tokenize_fa_en(target_query)
    strong_tokens = _strong_target_tokens(target_query)
    numeric_tokens = _numeric_target_tokens(target_query)
    best_score = -1
    best_url = ""
    for link in links:
        href = str(link.get("href") or "").strip()
        text = str(link.get("text") or "").strip()
        if not href:
            continue
        haystack_tokens = _tokenize_fa_en(f"{text} {href}")
        overlap = len(target_tokens & haystack_tokens)
        score = overlap * 10
        strong_overlap = len(strong_tokens & haystack_tokens) if strong_tokens else 0
        numeric_overlap = len(numeric_tokens & haystack_tokens) if numeric_tokens else 0
        score += strong_overlap * 14
        score += numeric_overlap * 18
        if strong_tokens and strong_overlap == 0:
            score -= 18
        if numeric_tokens and numeric_overlap == 0:
            score -= 24
        lower_href = href.lower()
        if any(pattern in lower_href for pattern in ("/search", "/best-selling", "/tag/", "/tags/", "/faq", "/help")):
            score -= 8
        if any(pattern in lower_href for pattern in ("/product/", "/item/", "/details", "/dp/", "/p/", "sku=", "dkp-")):
            score += 8
        if current_host and current_host in lower_href:
            score += 3
        if lower_href.startswith("https://") or lower_href.startswith("http://"):
            score += 1
        if score > best_score:
            best_score = score
            best_url = href
    return best_url


def _looks_like_detail_url(url: str) -> bool:
    parsed = urlparse(str(url or ""))
    lowered = parsed.path.lower()
    return any(
        marker in lowered
        for marker in ("/product/", "/item/", "/details", "/dp/", "/p/", "dkp-", "sku=")
    )


async def _extract_offers_from_snapshot_with_llm(
    *,
    snapshot: dict[str, Any],
    instruction: str,
    product_name: str,
) -> list[dict[str, str]]:
    snapshot_payload = {
        "url": snapshot.get("url", ""),
        "title": snapshot.get("title", ""),
        "actions": snapshot.get("actions", [])[:60] if isinstance(snapshot.get("actions"), list) else [],
        "links": snapshot.get("links", [])[:50] if isinstance(snapshot.get("links"), list) else [],
        "inputs": snapshot.get("inputs", [])[:40] if isinstance(snapshot.get("inputs"), list) else [],
        "text": str(snapshot.get("text", ""))[:12000],
    }
    prompt = (
        "You are a universal web extraction assistant.\n"
        "Extract seller offers from this page snapshot for the target product.\n"
        "Return JSON only in this format:\n"
        '{"offers":[{"seller_name":"...","discount":"yes|no|unknown","price_with_discount":"...",'
        '"price_without_discount":"...","url":"..."}]}\n'
        "Rules:\n"
        "- Do not invent sellers or prices.\n"
        "- Include only offers that match the target product.\n"
        "- Keep price strings readable numeric values.\n\n"
        f"TASK: {instruction}\n"
        f"TARGET PRODUCT: {product_name}\n"
        f"SNAPSHOT: {json.dumps(snapshot_payload, ensure_ascii=False)}"
    )
    try:
        response = await get_llm_client().generate(
            messages=[Message(role="user", content=prompt)],
            role=ModelRole.CODER,
            temperature=0.1,
            max_tokens=1600,
        )
    except Exception as exc:  # noqa: BLE001
        LOGGER.warning("Snapshot extraction failed", exc_info=exc)
        return []

    payload = _extract_json_object(response.content) or {}
    rows = _extract_offer_rows_from_payload(payload)
    if not rows:
        rows = _extract_offer_rows_from_payload(response.content)
    return _normalize_offer_rows(
        rows,
        product_name=product_name,
        fallback_url=str(snapshot.get("url") or ""),
    )


async def _collect_marketplace_offers_agentic(
    *,
    adapter: BrowserAdapter,
    context: ExecutionContext,
    marketplace_name: str,
    marketplace_url: str,
    product_name: str,
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    base_instruction = (
        f"Open {marketplace_name} at {marketplace_url} Find this exact product: '{product_name}'. "
        "If you are on a marketplace home/list page, use the visible search input to locate the exact product first. "
        "Then collect ALL visible seller offers for the same product and return JSON only: "
        '{"offers":[{"seller_name":"","discount":"yes|no|unknown","price_with_discount":"",'
        '"price_without_discount":"","url":""}]}. '
        "If a strategy fails, switch strategy and continue."
    )
    rows: list[dict[str, str]] = []
    attempts: list[dict[str, Any]] = []
    last_issue = ""

    for attempt_number in range(1, 5):
        step_instruction = base_instruction
        if attempt_number > 1:
            step_instruction = (
                f"{base_instruction} Previous attempt issue: {last_issue or 'no_rows'}. "
                "Re-observe the page, close blockers/popups if needed, and try a different path."
            )

        current_before = ""
        if adapter.page is not None:
            current_before = str(getattr(adapter.page, "url", "") or "").strip()
        keep_current_context = _looks_like_detail_url(current_before) and (
            _is_url_relevant_to_target(current_before, product_name)
        ) and (
            last_issue in {"agent_timeout", "llm_react_timeout", "no_rows_detected", "page_closed"}
        )

        if keep_current_context:
            step_instruction = (
                f"You are already on a candidate detail page on {marketplace_name} ({current_before}). "
                "Do not reset to home unless blocked. Collect ALL visible seller offers for the exact target product "
                'and return JSON only: {"offers":[{"seller_name":"","discount":"yes|no|unknown","price_with_discount":"","price_without_discount":"","url":""}]}. '
                "If blocked, recover by closing overlays, scrolling, or opening seller list sections."
            )
        else:
            # Ensure each attempt starts from a known page state.
            await adapter.execute(
                Capability.WEB_NAVIGATE,
                {"url": marketplace_url, "timeout": 90_000},
                context,
            )
            await adapter.execute(Capability.WEB_WAIT, {"timeout": 1200}, context)

        timed_out = False
        try:
            agent_result = await asyncio.wait_for(
                adapter.execute(
                    Capability.WEB_AGENT,
                    {"instruction": step_instruction},
                    context,
                ),
                timeout=180,
            )
        except asyncio.TimeoutError:
            timed_out = True
            agent_result = CapabilityResult.fail("agent_timeout")
        current_url = ""
        agent_payload = agent_result.data if isinstance(agent_result.data, dict) else {}
        agent_history = agent_payload.get("history")
        agent_history_size = len(agent_history) if isinstance(agent_history, list) else 0
        native_attempt = agent_payload.get("native_attempt")
        native_error = str(native_attempt.get("error") or "") if isinstance(native_attempt, dict) else ""
        page = adapter.page
        if page is not None:
            current_url = str(getattr(page, "url", "") or "").strip()

        agent_rows = _normalize_offer_rows(
            _extract_offer_rows_from_payload(agent_result.data),
            product_name=product_name,
            fallback_url=current_url,
        )
        rows = _merge_offer_rows(rows, agent_rows)

        snapshot = await _capture_page_snapshot(page) if page is not None else {"error": "page_missing"}
        snapshot_error = str(snapshot.get("error") or "").strip()
        if snapshot_error:
            attempts.append(
                {
                    "attempt": attempt_number,
                    "instruction": step_instruction,
                    "agent_success": agent_result.success,
                    "agent_error": "agent_timeout" if timed_out else agent_result.error,
                    "agent_action_type": str(agent_payload.get("action_type") or ""),
                    "agent_reason": str(agent_payload.get("reason") or ""),
                    "agent_history_size": agent_history_size,
                    "native_error": native_error,
                    "url": current_url,
                    "agent_rows": len(agent_rows),
                    "snapshot_rows": 0,
                    "total_rows": len(rows),
                    "snapshot_error": snapshot_error,
                },
            )
            last_issue = snapshot_error
            await adapter.execute(
                Capability.WEB_NAVIGATE,
                {"url": marketplace_url, "timeout": 90_000},
                context,
            )
            await adapter.execute(Capability.WEB_WAIT, {"timeout": 1500}, context)
            continue
        snapshot_rows = await _extract_offers_from_snapshot_with_llm(
            snapshot=snapshot,
            instruction=step_instruction,
            product_name=product_name,
        ) if snapshot else []
        rows = _merge_offer_rows(rows, snapshot_rows)

        if page is not None and not rows:
            links = snapshot.get("links", []) if isinstance(snapshot, dict) else []
            if isinstance(links, list):
                current_host = ""
                if current_url:
                    match = re.search(r"https?://([^/]+)", current_url)
                    current_host = match.group(1).lower() if match else ""
                candidate_url = _pick_best_target_link(
                    product_name,
                    [item for item in links if isinstance(item, dict)],
                    current_host=current_host,
                )
                if candidate_url:
                    nav = await adapter.execute(
                        Capability.WEB_NAVIGATE,
                        {"url": candidate_url, "timeout": 90_000},
                        context,
                    )
                    await adapter.execute(Capability.WEB_WAIT, {"timeout": 2500}, context)
                    last_issue = nav.error or last_issue
                    current_url = str(getattr(page, "url", "") or "").strip() if page is not None else current_url

                    if page is not None:
                        post_nav_snapshot = await _capture_page_snapshot(page)
                        post_nav_rows = await _extract_offers_from_snapshot_with_llm(
                            snapshot=post_nav_snapshot,
                            instruction=step_instruction,
                            product_name=product_name,
                        ) if not post_nav_snapshot.get("error") else []
                        rows = _merge_offer_rows(rows, post_nav_rows)

                        if not rows:
                            focused_instruction = (
                                f"You are already on a candidate product/detail page on {marketplace_name}. "
                                "Collect ALL visible seller offers for this exact product and return JSON only: "
                                '{"offers":[{"seller_name":"","discount":"yes|no|unknown","price_with_discount":"","price_without_discount":"","url":""}]}.'
                            )
                            try:
                                focused_result = await asyncio.wait_for(
                                    adapter.execute(
                                        Capability.WEB_AGENT,
                                        {"instruction": focused_instruction},
                                        context,
                                    ),
                                    timeout=120,
                                )
                            except asyncio.TimeoutError:
                                focused_result = None
                            if focused_result is not None:
                                focused_rows = _normalize_offer_rows(
                                    _extract_offer_rows_from_payload(focused_result.data),
                                    product_name=product_name,
                                    fallback_url=current_url,
                                )
                                rows = _merge_offer_rows(rows, focused_rows)

        attempts.append(
            {
                "attempt": attempt_number,
                "instruction": step_instruction,
                "agent_success": agent_result.success,
                "agent_error": "agent_timeout" if timed_out else agent_result.error,
                "agent_action_type": str(agent_payload.get("action_type") or ""),
                "agent_reason": str(agent_payload.get("reason") or ""),
                "agent_history_size": agent_history_size,
                "native_error": native_error,
                "url": current_url,
                "agent_rows": len(agent_rows),
                "snapshot_rows": len(snapshot_rows),
                "total_rows": len(rows),
            },
        )

        if rows:
            break

        await adapter.execute(Capability.WEB_SCROLL, {"direction": "down", "amount": 1500}, context)
        await adapter.execute(Capability.WEB_WAIT, {"timeout": 1800}, context)
        last_issue = ("agent_timeout" if timed_out else agent_result.error) or "no_rows_detected"

    return rows, {
        "mode": "agentic_dynamic",
        "attempts": attempts,
        "rows": len(rows),
        "last_issue": last_issue,
    }


def _write_excel(path: Path, rows: list[dict[str, str]]) -> None:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "SamsungPrices"
    seller_mode = any("seller_name" in row for row in rows)
    if seller_mode:
        sheet.append(["Name", "Seller", "Discount", "PriceWithDiscount", "PriceWithoutDiscount", "URL"])
        for row in rows:
            sheet.append(
                [
                    row.get("name", ""),
                    row.get("seller_name", ""),
                    row.get("discount", "unknown"),
                    row.get("price_with_discount", ""),
                    row.get("price_without_discount", ""),
                    row.get("url", ""),
                ],
            )
    else:
        sheet.append(["Name", "Price", "URL"])
        for row in rows:
            sheet.append([row["name"], row["price"], row["url"]])
    workbook.save(path)
    workbook.close()


async def _annotate_excel_with_plugin(path: Path) -> None:
    plugin = DesktopPlugin()
    await plugin.execute(
        "desktop.excel.write_cell",
        {
            "path": str(path),
            "sheet": "SamsungPrices",
            "cell": "H1",
            "value": "GeneratedAt",
        },
        {},
    )
    await plugin.execute(
        "desktop.excel.write_cell",
        {
            "path": str(path),
            "sheet": "SamsungPrices",
            "cell": "H2",
            "value": datetime.now(UTC).isoformat(),
        },
        {},
    )


def _verify_excel(path: Path) -> dict[str, Any]:
    workbook = openpyxl.load_workbook(path, data_only=True)
    try:
        sheet = workbook["SamsungPrices"] if "SamsungPrices" in workbook.sheetnames else workbook.active
        header = [str(cell.value or "").strip() for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
        seller_mode = len(header) >= 6 and header[:2] == ["Name", "Seller"]
        if seller_mode:
            rows = list(sheet.iter_rows(min_row=2, max_col=6, values_only=True))
            filtered = [row for row in rows if row and row[0] and row[1]]
            prices_valid = all(
                _parse_price_value(str(row[3] or row[4] or "")) is not None
                for row in filtered
            )
            return {
                "exists": path.exists(),
                "row_count": len(filtered),
                "seller_row_count": len(filtered),
                "prices_valid": prices_valid,
                "seller_mode": True,
            }

        rows = list(sheet.iter_rows(min_row=2, max_col=3, values_only=True))
        filtered = [row for row in rows if row and row[0] and row[1] and row[2]]
        samsung_rows = [row for row in filtered if _is_samsung_name(str(row[0]))]
        prices_valid = all(_parse_price_value(str(row[1])) is not None for row in samsung_rows)
        return {
            "exists": path.exists(),
            "row_count": len(filtered),
            "samsung_row_count": len(samsung_rows),
            "prices_valid": prices_valid,
            "seller_mode": False,
        }
    finally:
        workbook.close()


async def run_scenario_2(output_dir: Path) -> ScenarioResult:
    name = "scenario_2_digikala_seller_offers_excel"
    try:
        prompt = DIGIKALA_SCENARIO_EXACT_GOAL
        routed = await get_task_router().route(prompt)
        LOGGER.info("Scenario 2 routed", extra={"domain": routed.domain.value, "reason": routed.reason})
        brain_goal = DIGIKALA_SCENARIO_EXACT_GOAL
        brain_route = await get_task_router().route(brain_goal)
        brain_domain = brain_route.domain.value
        if brain_domain in {"generic", "desktop"}:
            brain_domain = "job_apply"

        session_id = f"scenario-2-{uuid4().hex[:10]}"
        brain = await get_brain()
        final_state = await brain.run(
            goal=brain_goal,
            domain=brain_domain,
            session_id=session_id,
            user_id="scenario-runner",
            user_preferences={"auto_approve": True},
            automation_mode=True,
        )

        rows, attempts = _extract_rows_from_brain_state(
            final_state,
            product_name=TARGET_DIGIKALA_PRODUCT,
        )
        if not rows:
            observation = final_state.get("current_observation")
            if isinstance(observation, dict):
                text_content = str(observation.get("text_content") or "")
                current_url = str(observation.get("page_url") or "")
                if text_content:
                    llm_rows = await _extract_offers_from_page_text_with_llm(
                        page_text=text_content,
                        current_url=current_url,
                        product_name=TARGET_DIGIKALA_PRODUCT,
                    )
                    rows = _merge_offer_rows(rows, llm_rows)

        state_persist = await _persist_brain_state_snapshot(
            session_id=session_id,
            goal=brain_goal,
            domain=brain_domain,
            final_state=final_state,
            rows=rows,
        )

        excel_path = output_dir / "digikala_s25_ultra_sellers.xlsx"
        _write_excel(excel_path, rows)
        await _annotate_excel_with_plugin(excel_path)
        verification = _verify_excel(excel_path)
        passed = (
            verification["exists"]
            and verification.get("seller_row_count", 0) >= 1
            and verification["prices_valid"]
        )
        artifact_event = await _emit_learning_artifact_event(
            session_id=session_id,
            final_state=final_state,
            scenario_name=name,
            row_count=len(rows),
            success=passed,
        )
        collection_meta = {
            "mode": "brain_core",
            "session_id": session_id,
            "brain_domain": brain_domain,
            "task_class": str(final_state.get("task_class") or ""),
            "todo_revision": int(final_state.get("todo_revision", 0) or 0),
            "brain_route": {
                "domain": brain_route.domain.value,
                "reason": brain_route.reason,
            },
            "task_status": _status_text(final_state.get("task_status")),
            "brain_error": str(final_state.get("error") or ""),
            "attempts": attempts,
            "rows": len(rows),
            "todo_list": [
                {
                    "todo_id": str(todo.get("todo_id") if isinstance(todo, dict) else getattr(todo, "todo_id", "")),
                    "status": str(todo.get("status") if isinstance(todo, dict) else getattr(todo, "status", "")),
                    "attempts": int(
                        (todo.get("attempts") if isinstance(todo, dict) else getattr(todo, "attempts", 0)) or 0,
                    ),
                    "title": str(todo.get("title") if isinstance(todo, dict) else getattr(todo, "title", "")),
                }
                for todo in (final_state.get("todo_list") or [])
            ][:20],
            "state_persist": state_persist,
            "artifact_event": artifact_event,
        }
        learning = _record_learning_event(
            output_dir=output_dir,
            scenario_name=name,
            instruction=prompt,
            success=passed,
            attempts=collection_meta.get("attempts", []),
            rows=rows,
            extra={
                "task_domain": routed.domain.value,
                "target_product": TARGET_DIGIKALA_PRODUCT,
                "verification": verification,
            },
        )
        qlora_queue = _queue_qlora_feedback_run(Path(learning["feedback_dataset"]))
        return ScenarioResult(
            name=name,
            passed=passed,
            details={
                "output_file": str(excel_path),
                "task_domain": routed.domain.value,
                "target_product": TARGET_DIGIKALA_PRODUCT,
                "extracted_rows": len(rows),
                "collection_meta": collection_meta,
                "verification": verification,
                "learning": learning,
                "qlora_queue": qlora_queue,
            },
            error=None if passed else "Digikala scenario verification failed",
        )
    except Exception as exc:  # noqa: BLE001
        LOGGER.exception("Scenario 2 failed")
        return ScenarioResult(name=name, passed=False, error=str(exc))
    finally:
        try:
            await close_event_bus()
        except Exception:  # noqa: BLE001
            pass


async def run_all(output_dir: Path) -> RunReport:
    output_dir.mkdir(parents=True, exist_ok=True)
    scenario_1 = await run_scenario_1(output_dir)
    scenario_2 = await run_scenario_2(output_dir)
    await close_llm_client()
    await close_event_bus()
    return RunReport(
        generated_at=datetime.now(UTC).isoformat(),
        output_dir=str(output_dir),
        scenario_1=scenario_1,
        scenario_2=scenario_2,
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Windows real-world headless scenarios.")
    parser.add_argument(
        "--output-dir",
        default=str(_default_output_dir()),
        help="Output folder for generated files and reports.",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    output_dir = Path(args.output_dir)
    log_path = output_dir / "windows_real_world_scenarios.log"
    _configure_logging(log_path)

    report = asyncio.run(run_all(output_dir))
    report_path = output_dir / "windows_real_world_scenarios_report.json"
    report_payload = asdict(report)
    report_payload["passed"] = report.passed
    report_path.write_text(json.dumps(report_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    LOGGER.info("Scenario report written to %s", report_path)
    LOGGER.info("All scenarios passed: %s", report.passed)
    print(json.dumps(report_payload, indent=2, ensure_ascii=True))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
