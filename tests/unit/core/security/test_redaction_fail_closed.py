from __future__ import annotations

import pytest

from aria.core.security.redaction import RedactionFailure, get_shared_redactor


class _BadString:
    def __str__(self) -> str:
        raise RuntimeError("cannot stringify")


def test_shared_redactor_masks_sensitive_content() -> None:
    redactor = get_shared_redactor()
    result = redactor.redact_payload(
        {
            "message": "email test@example.com and token=abc123",
            "raw_html": "<html>secret</html>",
        },
    )
    assert "test@example.com" not in str(result.payload)
    assert "redacted_raw_html" in result.payload
    assert result.sensitive_hits >= 1


def test_shared_redactor_fail_closed_on_serialization_error() -> None:
    redactor = get_shared_redactor()
    with pytest.raises(RedactionFailure):
        redactor.redact_payload({"payload": _BadString()}, fail_closed=True)

