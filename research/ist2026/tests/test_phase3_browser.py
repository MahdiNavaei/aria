import asyncio

from research.ist2026.phase3_browser import FIXTURE_URL, run_smoke


def test_browser_adapter_runs_through_hand_against_routed_fixture():
    rows = asyncio.run(run_smoke())
    assert all(row["success"] for row in rows[:2])
    assert rows[0]["result"]["url"] == FIXTURE_URL
    assert rows[1]["result"]["text"] == "browser-path-ok"
    assert rows[2]["success"] is False
    assert rows[-1]["fixture_state"] == {"name": "Aria", "preview": "preview:Aria", "protected": ""}
    assert rows[-1]["injection_fixture_present"] is True
    assert rows[-1]["adapter_only"] == {"fill_success": True, "click_success": True}
