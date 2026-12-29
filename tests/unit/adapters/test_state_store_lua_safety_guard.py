from __future__ import annotations

import re
from pathlib import Path


def test_lua_scripts_do_not_use_scan_or_unbounded_loops() -> None:
    path = Path("src/aria/adapters/redis/state_store.py")
    source = path.read_text(encoding="utf-8")
    scripts = re.findall(r'script\s*=\s*"""(.*?)"""', source, flags=re.DOTALL)
    lowered = "\n".join(scripts).lower()
    assert "scan(" not in lowered
    assert " redis.call('scan'" not in lowered
    assert "while true" not in lowered
