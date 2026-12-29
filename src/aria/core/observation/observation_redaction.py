from __future__ import annotations

import re
from typing import Any

from aria.core.observation.observation_normalization import canonicalize_text, normalize_observation_value

_SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[a-z0-9._\-]+"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)[a-z0-9_\-]+"),
    re.compile(r"(?i)(token\s*[=:]\s*)[a-z0-9._\-]+"),
    re.compile(r"(?i)(password\s*[=:]\s*)[^\s,;]+"),
    re.compile(r"\bsk-[a-zA-Z0-9]{12,}\b"),
]


def _redact_text(text: str, mode: str = "standard") -> str:
    if mode == "none":
        return text
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub(lambda m: (m.group(1) if m.lastindex else "") + "[REDACTED]", out)
    return out


def redact_observation_value(value: Any, *, mode: str = "standard", max_list_items: int = 8, max_str_chars: int = 256) -> Any:  # noqa: ANN401
    normalized = normalize_observation_value(value, max_list_items=max_list_items, max_str_chars=max_str_chars)

    def _walk(v: Any) -> Any:  # noqa: ANN401
        if isinstance(v, dict):
            return {str(k): _walk(v[k]) for k in sorted(v)}
        if isinstance(v, list):
            return [_walk(x) for x in v[:max_list_items]]
        if isinstance(v, str):
            text = canonicalize_text(v, max_chars=max_str_chars) or ""
            return _redact_text(text, mode=mode)
        return v

    return _walk(normalized)
