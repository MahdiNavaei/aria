from __future__ import annotations

from pathlib import Path
import re


def test_submit_hitl_response_defined_once() -> None:
    module_path = Path("src/aria/core/brain/nodes/hitl.py")
    content = module_path.read_text(encoding="utf-8")
    definition_count = len(
        re.findall(
            r"^async def submit_hitl_response\(",
            content,
            flags=re.MULTILINE,
        ),
    )
    assert definition_count == 1


def test_submit_hitl_response_prefers_cas_before_lock_fallback() -> None:
    module_path = Path("src/aria/core/brain/nodes/hitl.py")
    content = module_path.read_text(encoding="utf-8")
    cas_idx = content.find('if hasattr(store, "hitl_respond_if_waiting")')
    fallback_idx = content.find("lock_name = f\"hitl:response:{session_id}\"")
    assert cas_idx >= 0
    assert fallback_idx >= 0
    assert cas_idx < fallback_idx
