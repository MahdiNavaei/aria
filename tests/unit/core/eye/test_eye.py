from __future__ import annotations

import pytest

from aria.core.eye.eye import Eye, _parse_location
from aria.core.eye.models import PageState
from aria.core.eye.screenshot import Screenshot


def test_extract_elements_does_not_invent_coordinates() -> None:
    eye = Eye.__new__(Eye)
    elements = eye._extract_elements(
        {"elements": [{"type": "text", "text": "Example Domain",
                       "location": {"x": None, "y": "bad", "width": None, "height": 25}}]},
        width=200, height=100,
    )
    assert len(elements) == 1
    assert elements[0].location is None


@pytest.mark.asyncio
async def test_locate_element_refuses_missing_coordinates() -> None:
    class _ScreenshotService:
        async def capture(self):
            return object()

    class _VLM:
        async def locate_element(self, _screenshot, _description):
            return {"type": "text", "text": "Example Domain",
                    "location": {"x": None, "y": None, "width": None, "height": None}}

    eye = Eye.__new__(Eye)
    eye.screenshot_service = _ScreenshotService()
    eye.vlm = _VLM()
    assert await eye.locate_element("Example Domain") is None


@pytest.mark.parametrize("box", [
    {"x": -1, "y": 2, "width": 10, "height": 10},
    {"x": 2, "y": 2, "width": 0, "height": 10},
    {"x": 190, "y": 2, "width": 11, "height": 10},
    {"x": 2, "y": 95, "width": 10, "height": 6},
    {"x": "nan", "y": 2, "width": 10, "height": 10},
    {"x": False, "y": 2, "width": 10, "height": 10},
    {"x": 1.5, "y": 2, "width": 10, "height": 10},
])
def test_invalid_or_out_of_bounds_boxes_are_not_click_targets(box):
    assert _parse_location(box, width=200, height=100) is None


def test_valid_box_is_preserved():
    box = {"x": 190, "y": 90, "width": 10, "height": 10}
    assert _parse_location(box, width=200, height=100).model_dump() == box


@pytest.mark.asyncio
async def test_unusable_vlm_analysis_is_not_ready():
    class _Capture:
        async def capture(self, **kwargs):
            return Screenshot(b"fixture", 200, 100, "browser")

    class _VLM:
        async def analyze(self, *args, **kwargs):
            return {"raw": "not valid JSON"}

    eye = Eye.__new__(Eye)
    eye.screenshot_service = _Capture()
    eye.vlm = _VLM()
    observation = await eye.observe("generic")
    assert observation.state in {PageState.ERROR, PageState.BLOCKED}
    assert observation.is_blocked
    assert not observation.elements
