from __future__ import annotations

from aria.core.eye.models import Element, ElementType, Location


def test_element_accepts_numeric_value_payloads() -> None:
    element = Element(
        element_id="elem-rating",
        type=ElementType.OTHER,
        value=8.6,
        location=Location(x=10, y=20, width=30, height=40),
    )
    assert element.value == 8.6

