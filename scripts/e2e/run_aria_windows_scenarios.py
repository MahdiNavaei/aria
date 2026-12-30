"""ARIA-branded launcher for the frozen Windows real-world scenario runner."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys


def build_command(args: list[str], *, script_path: Path | None = None) -> list[str]:
    """Build the frozen runner command with an ARIA output default."""
    runner = script_path or Path(__file__).with_name("run_windows_real_world_scenarios.py")
    command = [sys.executable, str(runner), *args]
    has_output_dir = any(arg == "--output-dir" or arg.startswith("--output-dir=") for arg in args)
    is_help = any(arg in {"-h", "--help"} for arg in args)
    if not has_output_dir and not is_help:
        command.extend(["--output-dir", str(Path.home() / "Desktop" / "ARIAScenarioOutputs")])
    return command


def main(argv: list[str] | None = None) -> int:
    """Forward arguments to the frozen runner and preserve its exit code."""
    args = list(sys.argv[1:] if argv is None else argv)
    return subprocess.run(build_command(args), check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
