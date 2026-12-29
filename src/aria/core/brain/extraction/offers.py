"""Core offer extraction/persistence helpers (domain-agnostic)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from aria.core.brain.postconditions import infer_expected_artifacts
from aria.utils.net import extract_domains
from aria.utils.numbers import normalize_percentage_to_int, normalize_price_to_int
from aria.utils.paths import resolve_desktop_path, sha256_file


def domain_base_from_goal(goal: str) -> str:
    domains = extract_domains(goal)
    if not domains:
        return "generic"
    host = domains[0]
    # "example.co.uk" -> "example"
    first = host.split(".", 1)[0].strip().lower()
    return first or "generic"


def product_short_from_goal(goal: str) -> str:
    text = str(goal or "")
    lowered = text.lower()

    model = ""
    m = re.search(r"\bS(\d{1,3})\b", text, re.IGNORECASE)
    if m:
        model = f"s{m.group(1)}"

    suffix = ""
    for token in ("ultra", "pro", "plus", "max", "mini"):
        if re.search(rf"\b{token}\b", lowered):
            suffix = token
            break

    if model and suffix:
        return f"{model}_{suffix}"
    if model:
        return model
    return "product"


def partial_results_path(goal: str) -> Path:
    base = domain_base_from_goal(goal)
    return Path("data") / "temp" / f"{base}_partial_results.jsonl"


@dataclass(frozen=True)
class OfferRow:
    seller_name: str
    price: int
    has_discount: bool
    original_price: int | None
    discounted_price: int | None
    discount_percentage: int | None
    url: str | None = None

    def key(self) -> str:
        return f"{self.seller_name.strip().casefold()}::{self.price}"

    def to_excel_row(self) -> dict[str, Any]:
        return {
            "seller_name": self.seller_name,
            "price": int(self.price),
            "has_discount": bool(self.has_discount),
            "original_price": int(self.original_price) if self.original_price is not None else None,
            "discounted_price": int(self.discounted_price) if self.discounted_price is not None else None,
            "discount_percentage": int(self.discount_percentage) if self.discount_percentage is not None else None,
        }


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()


def iter_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                rows.append(payload)
    return rows


def coerce_offer_row(raw: dict[str, Any]) -> OfferRow | None:
    seller = str(raw.get("seller_name") or "").strip()
    if not seller:
        return None

    discounted = normalize_price_to_int(raw.get("discounted_price") or raw.get("price_with_discount") or raw.get("price"))
    original = normalize_price_to_int(raw.get("original_price") or raw.get("price_without_discount"))

    has_discount = bool(raw.get("has_discount"))
    if raw.get("discount") in {"yes", "true", True}:
        has_discount = True

    # If the model didn't set flags, infer from numbers.
    if original and discounted and discounted < original:
        has_discount = True
    if discounted is None and original is not None:
        discounted = original
    if discounted is None:
        return None

    pct = normalize_percentage_to_int(raw.get("discount_percentage"))
    if pct is None and has_discount and original and discounted and original > 0:
        pct = int(round((original - discounted) / original * 100))
        if pct < 0 or pct > 100:
            pct = None

    url = str(raw.get("url") or "").strip() or None
    return OfferRow(
        seller_name=seller,
        price=int(discounted),
        has_discount=bool(has_discount),
        original_price=int(original) if original is not None else None,
        discounted_price=int(discounted) if discounted is not None else None,
        discount_percentage=int(pct) if pct is not None else None,
        url=url,
    )


def validate_offer_row(row: OfferRow) -> tuple[bool, str]:
    if not isinstance(row.seller_name, str) or not row.seller_name.strip():
        return False, "invalid_seller_name"
    if not isinstance(row.price, int) or row.price <= 0:
        return False, "invalid_price"
    if row.has_discount:
        if row.original_price is None or row.discounted_price is None:
            return False, "discount_missing_prices"
        if row.discounted_price >= row.original_price:
            return False, "discount_price_order"
        if row.discount_percentage is not None and not (0 <= row.discount_percentage <= 100):
            return False, "discount_percentage_range"
    return True, ""


def build_excel_from_jsonl(
    *,
    jsonl_path: Path,
    excel_path: Path,
) -> dict[str, Any]:
    rows = iter_jsonl(jsonl_path)
    offers: list[OfferRow] = []
    invalid: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    for raw in rows:
        offer = coerce_offer_row(raw)
        if offer is None:
            invalid.append({"reason": "coerce_failed", "row": raw})
            continue
        ok, reason = validate_offer_row(offer)
        if not ok:
            invalid.append({"reason": reason, "row": raw})
            continue
        key = offer.key()
        if key in seen_keys:
            continue
        seen_keys.add(key)
        offers.append(offer)

    excel_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([offer.to_excel_row() for offer in offers])
    # Ensure required columns exist even when no rows.
    required_cols = [
        "seller_name",
        "price",
        "has_discount",
        "original_price",
        "discounted_price",
        "discount_percentage",
    ]
    for col in required_cols:
        if col not in df.columns:
            df[col] = []
    df = df[required_cols]
    df.to_excel(excel_path, index=False)

    return {
        "rows_written": int(len(offers)),
        "rows_invalid": int(len(invalid)),
        "invalid_samples": invalid[:8],
        "excel_sha256": sha256_file(excel_path),
    }


def default_excel_path(goal: str) -> Path:
    # If user explicitly requested an output artifact name/path (e.g. "price.xlsx"),
    # honor it so post-conditions verify the exact requested file.
    for expected in infer_expected_artifacts(goal):
        candidate = Path(str(expected))
        if candidate.suffix.casefold() in {".xlsx", ".xls"}:
            return candidate

    base = domain_base_from_goal(goal)
    product = product_short_from_goal(goal)
    filename = f"{base}_{product}_sellers.xlsx"
    return resolve_desktop_path() / filename
