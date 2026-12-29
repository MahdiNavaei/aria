from __future__ import annotations

from typing import Any

from aria.core.observation.observation_normalization import normalize_observation_value
from aria.core.observation.observation_redaction import redact_observation_value


def normalize_channel_payload(
    payload: dict[str, Any] | None,
    *,
    max_list_items: int,
    max_str_chars: int,
    redaction_mode: str,
) -> dict[str, Any]:
    data = dict(payload or {})
    out: dict[str, Any] = {}
    for key in sorted(data.keys(), key=lambda x: str(x)):
        value = redact_observation_value(data[key], mode=redaction_mode, max_list_items=max_list_items, max_str_chars=max_str_chars)
        out[str(key)] = normalize_observation_value(value, max_list_items=max_list_items, max_str_chars=max_str_chars, max_depth=5)
    return out
