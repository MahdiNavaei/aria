from __future__ import annotations

from aria.core.events.baggage_policy import apply_boundary_policy


def test_baggage_cleared_on_untrusted_boundary() -> None:
    result = apply_boundary_policy(
        {
            "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
            "baggage": {"tenant_id": "t1", "secret": "token"},
        },
        boundary_name="hand_external_tool",
    )
    assert result.applied is True
    assert result.context.baggage == {}
    assert set(result.dropped_keys) == {"secret", "tenant_id"}


def test_allowlisted_baggage_keys_survive() -> None:
    result = apply_boundary_policy(
        {
            "traceparent": "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
            "baggage": {"tenant_id": "t1", "locale": "fa-IR", "secret": "token"},
        },
        boundary_name="mcp_connector",
    )
    assert result.applied is True
    assert result.context.baggage == {"tenant_id": "t1", "locale": "fa-IR"}
    assert result.dropped_keys == ["secret"]
