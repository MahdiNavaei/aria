from __future__ import annotations

from aria.core.eye.observation_diff import compute_screenshot_hash


def test_screenshot_hash_covers_full_image_content() -> None:
    common_prefix = "a" * 10_000

    first = compute_screenshot_hash(common_prefix + "left-tail")
    second = compute_screenshot_hash(common_prefix + "right-tail")

    assert first != second
    assert len(first) == 64
