from __future__ import annotations

import json
import math
import unicodedata
from datetime import datetime
from typing import Any

PERSIAN_ARABIC_CHAR_MAP = {
    ord("ي"): "ی",
    ord("ك"): "ک",
    ord("ة"): "ه",
    ord("أ"): "ا",
    ord("إ"): "ا",
    ord("ؤ"): "و",
    ord("ئ"): "ی",
}
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"
LATIN_DIGITS = "0123456789"
DIGIT_MAP = {ord(a): LATIN_DIGITS[i] for i, a in enumerate(PERSIAN_DIGITS)}
DIGIT_MAP.update({ord(a): LATIN_DIGITS[i] for i, a in enumerate(ARABIC_DIGITS)})


def clamp01(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(v) or math.isinf(v):
        return default
    return max(0.0, min(1.0, v))


def canonicalize_text(value: Any, *, max_chars: int = 256) -> str | None:
    if value is None:
        return None
    text = str(value)
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(PERSIAN_ARABIC_CHAR_MAP)
    text = text.translate(DIGIT_MAP)
    text = text.replace("\u200c", " ").replace("\u200d", " ")
    text = " ".join(text.split())
    if max_chars > 0 and len(text) > max_chars:
        return text[: max(8, max_chars) - 3] + "..."
    return text


def canonicalize_scalar(value: Any, *, max_str_chars: int = 256) -> Any:  # noqa: ANN401
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return round(value, 6)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        return canonicalize_text(value, max_chars=max_str_chars)
    return None


def normalize_observation_value(
    value: Any,
    *,
    max_list_items: int = 8,
    max_str_chars: int = 256,
    max_depth: int = 4,
) -> Any:  # noqa: ANN401
    if max_depth <= 0:
        if isinstance(value, dict):
            return {"_truncated": True, "kind": "dict"}
        if isinstance(value, list):
            return ["_truncated"]
        return canonicalize_scalar(value, max_str_chars=max_str_chars)
    scalar = canonicalize_scalar(value, max_str_chars=max_str_chars)
    if scalar is not None or value is None or isinstance(value, (bool, int, float, str, datetime)):
        return scalar
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key in sorted(value.keys(), key=lambda x: str(x)):
            out[str(key)] = normalize_observation_value(
                value[key],
                max_list_items=max_list_items,
                max_str_chars=max_str_chars,
                max_depth=max_depth - 1,
            )
        return out
    if isinstance(value, (list, tuple, set)):
        items = list(value)
        out = [
            normalize_observation_value(x, max_list_items=max_list_items, max_str_chars=max_str_chars, max_depth=max_depth - 1)
            for x in items[:max_list_items]
        ]
        if len(items) > max_list_items:
            out.append({"_truncated": True, "omitted": len(items) - max_list_items})
        return out
    return canonicalize_text(value, max_chars=max_str_chars)


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def normalize_signal_key(key: Any) -> str:
    return canonicalize_text(key, max_chars=120) or "unknown"
