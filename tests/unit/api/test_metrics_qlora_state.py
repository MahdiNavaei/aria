from __future__ import annotations

import json

from aria.api.routes import metrics as metrics_module


def _write_qlora_config(tmp_path, *, enabled: bool) -> None:  # noqa: ANN001
    config_dir = tmp_path / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "qlora.yaml"
    config_file.write_text(
        "qlora:\n  background:\n    enabled: " + ("true" if enabled else "false") + "\n",
        encoding="utf-8",
    )


def _write_runs(tmp_path, rows: list[dict[str, str]]) -> None:  # noqa: ANN001
    runs_dir = tmp_path / "data" / "qlora"
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / "runs.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def test_load_qlora_state_enabled_with_pending_and_no_worker_is_idle(monkeypatch, tmp_path) -> None:  # noqa: ANN001
    _write_qlora_config(tmp_path, enabled=True)
    _write_runs(tmp_path, [{"status": "planned"}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(metrics_module, "_detect_qlora_worker_process", lambda: False)

    state = metrics_module._load_qlora_state()
    assert state["worker_status"] == "idle"
    assert state["pending_runs"] == 1
    assert state["running_runs"] == 0


def test_load_qlora_state_enabled_with_worker_process_is_running(monkeypatch, tmp_path) -> None:  # noqa: ANN001
    _write_qlora_config(tmp_path, enabled=True)
    _write_runs(tmp_path, [])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(metrics_module, "_detect_qlora_worker_process", lambda: True)

    state = metrics_module._load_qlora_state()
    assert state["worker_status"] == "running"
    assert state["pending_runs"] == 0
    assert state["running_runs"] == 0


def test_load_qlora_state_disabled(monkeypatch, tmp_path) -> None:  # noqa: ANN001
    _write_qlora_config(tmp_path, enabled=False)
    _write_runs(tmp_path, [{"status": "running"}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(metrics_module, "_detect_qlora_worker_process", lambda: True)

    state = metrics_module._load_qlora_state()
    assert state["worker_status"] == "disabled"
    assert state["running_runs"] == 1
