"""Observation Diffing for action verification.

Compares consecutive screenshots/observations to:
- Detect what changed after an action
- Skip redundant VLM calls when nothing changed
- Verify action success
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ObservationDiff:
    """Result of comparing two observations."""

    changed: bool
    url_changed: bool = False
    elements_changed: bool = False
    blockers_changed: bool = False
    new_elements: list[dict[str, Any]] = field(default_factory=list)
    removed_elements: list[dict[str, Any]] = field(default_factory=list)
    change_summary: str = ""


def compute_screenshot_hash(image_base64: str) -> str:
    """Compute a simple hash of screenshot content.

    For production, use perceptual hashing (pHash) via imagehash library.
    This is a fast content hash for basic change detection.
    """
    return hashlib.md5(image_base64[:10000].encode()).hexdigest()


def diff_observations(
    prev: dict[str, Any] | None,
    current: dict[str, Any] | None,
) -> ObservationDiff:
    """Compare two observation dicts and return the diff.

    Args:
        prev: Previous observation dict (from last observe() call)
        current: Current observation dict

    Returns:
        ObservationDiff with change details
    """
    if prev is None or current is None:
        return ObservationDiff(changed=True, change_summary="No previous observation to compare")

    url_changed = prev.get("url") != current.get("url")
    blockers_changed = prev.get("blockers") != current.get("blockers")

    # Compare element sets
    prev_elements = {_element_key(e) for e in (prev.get("elements") or [])}
    curr_elements = {_element_key(e) for e in (current.get("elements") or [])}
    elements_changed = prev_elements != curr_elements

    new_elements = [
        e for e in (current.get("elements") or [])
        if _element_key(e) not in prev_elements
    ]
    removed_elements = [
        e for e in (prev.get("elements") or [])
        if _element_key(e) not in curr_elements
    ]

    changed = url_changed or elements_changed or blockers_changed

    # Build summary
    parts = []
    if url_changed:
        parts.append(f"URL: {prev.get('url', '?')} -> {current.get('url', '?')}")
    if new_elements:
        parts.append(f"{len(new_elements)} new element(s)")
    if removed_elements:
        parts.append(f"{len(removed_elements)} removed element(s)")
    if blockers_changed:
        parts.append("Blockers changed")

    return ObservationDiff(
        changed=changed,
        url_changed=url_changed,
        elements_changed=elements_changed,
        blockers_changed=blockers_changed,
        new_elements=new_elements,
        removed_elements=removed_elements,
        change_summary="; ".join(parts) if parts else "No changes detected",
    )


def _element_key(element: dict[str, Any]) -> str:
    """Create a hashable key for an element for comparison."""
    return f"{element.get('type', '')}:{element.get('text', '')}:{element.get('selector', '')}"
