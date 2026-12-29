from __future__ import annotations

import pytest

from scripts.redis_failover_drill import _run_drill


@pytest.mark.integration
@pytest.mark.asyncio
async def test_failover_drill_single_primary_path_a_has_single_terminal_apply() -> None:
    result = await _run_drill(workers=8, rounds=5)
    assert result["applied"] == 1
    assert result["final_status"] == "expired"
