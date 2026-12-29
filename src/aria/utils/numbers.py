"""Numeric normalization utilities (Persian/Arabic digits, prices, percentages)."""

from __future__ import annotations

import re
from typing import Any

_PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_ARABIC_INDIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
_LATIN_DIGITS = "0123456789"

_DIGIT_TRANSLATION = str.maketrans(
    {**{p: l for p, l in zip(_PERSIAN_DIGITS, _LATIN_DIGITS)}, **{a: l for a, l in zip(_ARABIC_INDIC_DIGITS, _LATIN_DIGITS)}},
)

_CURRENCY_TOKENS = (
    "تومان",
    "تومن",
    "ریال",
    "irr",
    "irt",
    "rial",
    "toman",
    "﷼",
)


def normalize_digits(text: str) -> str:
    """Convert Persian/Arabic-Indic digits to Latin digits."""
    return str(text or "").translate(_DIGIT_TRANSLATION)


def normalize_price_to_int(value: Any) -> int | None:  # noqa: ANN401
    """Normalize a price-like value to an integer.

    Handles:
    - Persian numerals (۱۲۳۴۵)
    - Arabic-Indic numerals (١٢٣٤٥)
    - comma/thousands separators (12,345,678 / ۱۲٬۳۴۵٬۶۷۸)
    - currency words (تومان / ریال / IRR / IRT)

    Returns None if no digits are found.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return int(value) if value.is_integer() else int(value)

    text = normalize_digits(str(value))
    lowered = text.lower()
    for token in _CURRENCY_TOKENS:
        lowered = lowered.replace(token, "")

    # Remove common separators/spaces.
    lowered = lowered.replace(",", "")
    lowered = lowered.replace("٬", "")
    lowered = lowered.replace("،", "")
    lowered = lowered.replace(" ", "")
    lowered = lowered.replace("\u200c", "")  # ZWNJ

    groups = re.findall(r"\d+", lowered)
    if not groups:
        return None
    digits = "".join(groups)
    try:
        return int(digits)
    except ValueError:
        return None


def normalize_percentage_to_int(value: Any) -> int | None:  # noqa: ANN401
    """Extract and normalize a percentage value to an int in [0, 100] if possible."""
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 <= value <= 100 else None
    text = normalize_digits(str(value))
    m = re.search(r"(\d{1,3})", text)
    if not m:
        return None
    try:
        pct = int(m.group(1))
    except ValueError:
        return None
    return pct if 0 <= pct <= 100 else None

