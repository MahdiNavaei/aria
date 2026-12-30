from pathlib import Path

from aria.utils.mem0_environment import configure_mem0_environment


def test_mem0_defaults_off_and_uses_runtime_data_directory(tmp_path: Path) -> None:
    env: dict[str, str] = {}
    configure_mem0_environment(env, runtime_root=tmp_path)
    assert env == {"MEM0_TELEMETRY": "false", "MEM0_DIR": str(tmp_path / "data" / "mem0")}
    assert not (tmp_path / "data").exists()


def test_mem0_explicit_opt_in_and_directory_are_preserved(tmp_path: Path) -> None:
    env = {"MEM0_TELEMETRY": " YES ", "MEM0_DIR": "custom/memory"}
    configure_mem0_environment(env, runtime_root=tmp_path)
    assert env == {"MEM0_TELEMETRY": "true", "MEM0_DIR": "custom/memory"}


def test_mem0_invalid_or_empty_telemetry_value_fails_closed(tmp_path: Path) -> None:
    for value in ("", "false", "unchecked", "garbage", "0"):
        env = {"MEM0_TELEMETRY": value, "MEM0_DIR": " "}
        configure_mem0_environment(env, runtime_root=tmp_path)
        assert env["MEM0_TELEMETRY"] == "false"
        assert env["MEM0_DIR"] == str(tmp_path / "data" / "mem0")
