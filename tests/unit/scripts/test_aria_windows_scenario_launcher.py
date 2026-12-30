from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from scripts.e2e.run_aria_windows_scenarios import build_command, main


def test_aria_scenario_launcher_adds_brand_default(monkeypatch) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: Path("/home/tester"))
    command = build_command(["--scenario", "scenario01"], script_path=Path("runner.py"))
    assert command[1] == "runner.py"
    assert command[-2:] == ["--output-dir", "/home/tester/Desktop/ARIAScenarioOutputs"]


def test_aria_scenario_launcher_preserves_explicit_output_dir() -> None:
    args = ["--output-dir", "/tmp/custom", "--scenario", "scenario02"]
    command = build_command(args, script_path=Path("runner.py"))
    assert command[2:] == args


def test_aria_scenario_launcher_preserves_equals_form_and_help() -> None:
    assert "--output-dir" not in build_command(["--output-dir=/tmp/custom"])
    assert "--output-dir" not in build_command(["--help"])


def test_aria_scenario_launcher_returns_runner_exit_code(monkeypatch) -> None:
    captured: list[list[str]] = []

    def fake_run(command: list[str], *, check: bool) -> SimpleNamespace:
        captured.append(command)
        assert check is False
        return SimpleNamespace(returncode=7)

    monkeypatch.setattr("scripts.e2e.run_aria_windows_scenarios.subprocess.run", fake_run)
    assert main(["--output-dir=/tmp/custom", "--scenario", "scenario03"]) == 7
    assert captured[0][-3:] == ["--output-dir=/tmp/custom", "--scenario", "scenario03"]
