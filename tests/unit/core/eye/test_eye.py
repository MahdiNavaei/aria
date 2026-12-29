from __future__ import annotations

import pytest

from aria.core.eye.eye import Eye


def test_extract_elements_coerces_null_and_invalid_coordinates_to_zero() -> None:
    eye = Eye.__new__(Eye)

    elements = eye._extract_elements(  # noqa: SLF001
        {
            "elements": [
                {
                    "type": "text",
                    "text": "Example Domain",
                    "location": {"x": None, "y": "bad", "width": None, "height": 25},
                },
            ],
        },
    )

    assert len(elements) == 1
    assert elements[0].location is not None
    assert elements[0].location.model_dump() == {"x": 0, "y": 0, "width": 0, "height": 25}


@pytest.mark.asyncio
async def test_locate_element_coerces_null_coordinates_to_zero() -> None:
    class _ScreenshotService:
        async def capture(self):
            return object()

    class _VLM:
        async def locate_element(self, _screenshot, _description):
            return {
                "type": "text",
                "text": "Example Domain",
                "location": {"x": None, "y": None, "width": None, "height": None},
            }

    eye = Eye.__new__(Eye)
    eye.screenshot_service = _ScreenshotService()
    eye.vlm = _VLM()

    element = await eye.locate_element("Example Domain")

    assert element is not None
    assert element.location is not None
    assert element.location.model_dump() == {"x": 0, "y": 0, "width": 0, "height": 0}
