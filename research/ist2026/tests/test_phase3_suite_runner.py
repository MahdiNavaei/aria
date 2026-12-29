import json

import pytest

from research.ist2026.phase3_experiment import raw_hash
from research.ist2026.runners.phase3_suite import completed_keys, pending_scenarios, raw_path_for, run_suite_with_event_cleanup


def test_pending_scenarios_skip_only_hash_valid_real_model_terminal_rows(tmp_path, monkeypatch):
    raw = tmp_path / "rows.jsonl"
    good = {"scenario_id": "GIT-01", "repeat": 0, "configuration": "B3", "scenario_set_hash": "hash", "model_reported": "qwen", "terminal": "completed"}
    good["raw_hash"] = raw_hash(good)
    fake = dict(good, scenario_id="GIT-02", model_reported="test-model")
    fake["raw_hash"] = raw_hash(fake)
    raw.write_text("\n".join(json.dumps(row) for row in (good, fake)) + "\n", encoding="utf-8")
    monkeypatch.setattr("research.ist2026.runners.phase3_suite.manifest_hash", lambda: "hash")
    assert completed_keys(raw, "B3") == {("GIT-01", 0)}


def test_runner_rejects_unimplemented_ablation_domain_pair():
    with pytest.raises(ValueError, match="No implemented production runner"):
        raw_path_for("A2", "browser")


def test_pending_suite_has_frozen_git_work_when_not_resuming():
    assert len(pending_scenarios("B3", "git", 1, resume=False)) == 15


def test_standalone_suite_closes_event_bus(monkeypatch):
    closed = False

    async def fake_run(*_args, **_kwargs):
        return [{"terminal": "completed"}]

    async def fake_close():
        nonlocal closed
        closed = True

    monkeypatch.setattr("research.ist2026.runners.phase3_suite.run_suite", fake_run)
    monkeypatch.setattr("research.ist2026.runners.phase3_suite.close_event_bus", fake_close)
    import asyncio
    assert asyncio.run(run_suite_with_event_cleanup("B3", "git", 1)) == [{"terminal": "completed"}]
    assert closed
