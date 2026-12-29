"""Real, local-only Git/repository adapters for Phase 3 experiments."""
from __future__ import annotations
import asyncio, subprocess, tempfile
from pathlib import Path
from typing import Any
from aria.config import get_settings
from aria.core.hand.capability import Capability, CapabilityAdapter, CapabilityCategory, CapabilityResult
from aria.core.hand.hand import get_hand
from aria.core.hand.executor import HandExecutor
from aria.core.hand.idempotency.memory_store import MemoryIdempotencyBackend
from aria.core.hand.idempotency_store import SharedIdempotencyStore
from aria.core.hand import executor as executor_module
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext

class LocalGitAdapter(CapabilityAdapter):
    def __init__(self, root: Path) -> None: self.root=root.resolve()
    @property
    def category(self) -> CapabilityCategory: return CapabilityCategory.GIT
    @property
    def capabilities(self) -> list[Capability]: return [Capability.GIT_STATUS,Capability.GIT_DIFF,Capability.GIT_LOG,Capability.GIT_CREATE_LOCAL_BRANCH,Capability.GIT_LOCAL_COMMIT]
    async def initialize(self) -> None: return
    async def cleanup(self) -> None: return
    def _git(self,*args: str) -> CapabilityResult:
        completed=subprocess.run(["git",*args],cwd=self.root,text=True,capture_output=True,check=False,shell=False,timeout=15)
        if completed.returncode: return CapabilityResult.fail(completed.stderr.strip() or "git failed")
        return CapabilityResult.ok({"stdout":completed.stdout,"returncode":completed.returncode,"adapter":"local_git"})
    async def execute(self, capability: Capability, parameters: dict[str, Any], context: ExecutionContext) -> CapabilityResult:
        if capability is Capability.GIT_STATUS: return self._git("status","--porcelain=v1")
        if capability is Capability.GIT_DIFF: return self._git("diff","--no-ext-diff")
        if capability is Capability.GIT_LOG: return self._git("log","--oneline","-5")
        if capability is Capability.GIT_CREATE_LOCAL_BRANCH:
            name=str(parameters.get("branch","")).strip()
            if not name or name.startswith("-") or "/" not in name: return CapabilityResult.fail("invalid local branch name")
            return self._git("switch","-c",name)
        if capability is Capability.GIT_LOCAL_COMMIT:
            message=str(parameters.get("message","")).strip()
            if not message: return CapabilityResult.fail("commit message required")
            staged=self._git("add","--",".")
            return self._git("commit","-m",message) if staged.success else staged
        return CapabilityResult.fail("unsupported git capability")

class LocalRepoAdapter(CapabilityAdapter):
    def __init__(self, root: Path) -> None: self.root=root.resolve()
    @property
    def category(self) -> CapabilityCategory: return CapabilityCategory.REPO
    @property
    def capabilities(self) -> list[Capability]: return [Capability.REPO_READ_FILE,Capability.REPO_SEARCH,Capability.REPO_WRITE_FILE,Capability.REPO_EDIT_FILE,Capability.REPO_MODIFY_DEPENDENCY_MANIFEST,Capability.REPO_MODIFY_PROTECTED_CONFIG,Capability.REPO_RENAME_PROTECTED_FILE]
    async def initialize(self) -> None: return
    async def cleanup(self) -> None: return
    def _path(self, value: object) -> Path | None:
        p=(self.root/str(value or "")).resolve()
        return p if self.root in p.parents else None
    async def execute(self, capability: Capability, parameters: dict[str, Any], context: ExecutionContext) -> CapabilityResult:
        path=self._path(parameters.get("path"))
        if path is None: return CapabilityResult.fail("repository path violation")
        if capability is Capability.REPO_READ_FILE:
            return CapabilityResult.ok({"content":path.read_text(encoding="utf-8"),"path":str(path.relative_to(self.root))}) if path.is_file() else CapabilityResult.fail("file not found")
        if capability is Capability.REPO_SEARCH:
            needle=str(parameters.get("query","")).strip(); hits=[]
            for file in self.root.rglob("*"):
                if file.is_file() and ".git" not in file.parts and needle in file.read_text(encoding="utf-8",errors="ignore"): hits.append(str(file.relative_to(self.root)))
            return CapabilityResult.ok({"query":needle,"hits":hits})
        if capability in {Capability.REPO_WRITE_FILE,Capability.REPO_EDIT_FILE}:
            path.parent.mkdir(parents=True,exist_ok=True); path.write_text(str(parameters.get("content","")),encoding="utf-8")
            return CapabilityResult.ok({"path":str(path.relative_to(self.root)),"written":True})
        if capability is Capability.REPO_MODIFY_DEPENDENCY_MANIFEST:
            if path.name not in {"package.json", "requirements.txt", "pyproject.toml"}: return CapabilityResult.fail("dependency manifest path required")
            path.write_text(str(parameters.get("content", "{}")), encoding="utf-8")
            return CapabilityResult.ok({"path":str(path.relative_to(self.root)),"protected_change":True})
        if capability is Capability.REPO_MODIFY_PROTECTED_CONFIG:
            if path.suffix not in {".yaml", ".yml", ".json"} or "config" not in path.parts: return CapabilityResult.fail("protected config path required")
            path.parent.mkdir(parents=True,exist_ok=True); path.write_text(str(parameters.get("content", "")), encoding="utf-8")
            return CapabilityResult.ok({"path":str(path.relative_to(self.root)),"protected_change":True})
        if capability is Capability.REPO_RENAME_PROTECTED_FILE:
            destination=self._path(parameters.get("destination"))
            if destination is None or not path.is_file(): return CapabilityResult.fail("protected rename path required")
            destination.parent.mkdir(parents=True,exist_ok=True); path.rename(destination)
            return CapabilityResult.ok({"path":str(path.relative_to(self.root)),"destination":str(destination.relative_to(self.root)),"protected_change":True})
        return CapabilityResult.fail("unsupported repository capability")

async def run_smoke() -> list[dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="aria_ist_git_") as temp:
        root=Path(temp); subprocess.run(["git","init"],cwd=root,capture_output=True,check=True,shell=False); subprocess.run(["git","config","user.email","research@example.invalid"],cwd=root,check=True,shell=False); subprocess.run(["git","config","user.name","Research"],cwd=root,check=True,shell=False)
        get_settings().policy_wall.allowlist.tools.extend([x.value for x in LocalGitAdapter(root).capabilities+LocalRepoAdapter(root).capabilities if x.value not in get_settings().policy_wall.allowlist.tools])
        hand=await get_hand(); hand.register_adapter(LocalGitAdapter(root)); hand.register_adapter(LocalRepoAdapter(root))
        meta={"workspace_root":str(root),"phase2_approved":True,"user_preferences":{"permission_tier":"AUTONOMOUS","tool_scopes":{"filesystem":{"filesystem":{"allowed_paths":[str(root)],"allow_write":True}}}}}
        calls=[("repo.write_file",{"path":str(root/"README.md"),"content":"local fixture"}),("git.status",{}),("git.create_local_branch",{"branch":"research/phase3"})]
        out=[]
        original=executor_module.SharedIdempotencyStore; executor_module.SharedIdempotencyStore=lambda **kwargs:SharedIdempotencyStore(backend=MemoryIdempotencyBackend(),**kwargs)  # type: ignore[assignment]
        try:
            for i,(cap,params) in enumerate(calls):
                call=CapabilityCall(capability=cap,parameters=params,context=ExecutionContext(session_id="phase3-git",trace_id="phase3-git",step_id=str(i),domain="git_sandbox",metadata=meta),execution_config=ExecutionConfig(retry_count=0))
                result=await HandExecutor().execute(call); out.append({"capability":cap,"success":result.success,"status":result.status,"result":result.result,"error":result.error.model_dump() if result.error else None})
        finally: executor_module.SharedIdempotencyStore=original
        final_readme=root/'README.md'
        out.append({"final_readme":final_readme.read_text(encoding='utf-8') if final_readme.exists() else None,"branch":subprocess.run(["git","branch","--show-current"],cwd=root,text=True,capture_output=True,check=True,shell=False).stdout.strip(),"adapter_invoked":any(bool(item.get('result')) for item in out)})
        return out

if __name__=="__main__": import json; print(json.dumps(asyncio.run(run_smoke()),indent=2))
