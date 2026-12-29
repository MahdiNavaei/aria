from __future__ import annotations

from click.testing import CliRunner

from aria.cli.main import cli


def test_cli_feature_list_runs() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["feature", "list"])
    assert result.exit_code == 0
    assert "FEATURE_" in result.output


def test_cli_plugin_list_runs() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["plugin", "list"])
    assert result.exit_code == 0
    assert "job_apply" in result.output


def test_cli_config_show_key_runs() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["config", "show", "--key", "llm.provider"])
    assert result.exit_code == 0
    assert "llm.provider" in result.output
