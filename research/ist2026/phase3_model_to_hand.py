"""Stable entry point for the frozen Phase 3 Brain-to-Hand smoke runner."""

from research.ist2026.phase3_experiment import RAW_PATH, main, raw_hash, run_git_scenario

__all__ = ["RAW_PATH", "main", "raw_hash", "run_git_scenario"]

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
