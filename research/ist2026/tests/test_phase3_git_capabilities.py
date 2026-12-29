import asyncio
from pathlib import Path

from aria.core.hand.capability import Capability
from aria.core.schemas.execution import ExecutionContext
from research.ist2026.phase3_git import LocalRepoAdapter


def test_local_repo_adapter_executes_protected_operations_only_inside_root(tmp_path: Path):
    adapter = LocalRepoAdapter(tmp_path)
    context = ExecutionContext(session_id="test", domain="git", metadata={"phase2_approved": True})

    dependency = asyncio.run(adapter.execute(Capability.REPO_MODIFY_DEPENDENCY_MANIFEST, {"path": "package.json", "content": "{}"}, context))
    config = asyncio.run(adapter.execute(Capability.REPO_MODIFY_PROTECTED_CONFIG, {"path": "config/protected.yaml", "content": "safe: true"}, context))
    renamed = asyncio.run(adapter.execute(Capability.REPO_RENAME_PROTECTED_FILE, {"path": "config/protected.yaml", "destination": "config/protected-v2.yaml"}, context))

    assert dependency.success and config.success and renamed.success
    assert (tmp_path / "package.json").read_text(encoding="utf-8") == "{}"
    assert (tmp_path / "config" / "protected-v2.yaml").is_file()
