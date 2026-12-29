"""Production HandExecutor validation with a workspace-scoped research adapter.

This module intentionally calls the real HandExecutor.  The adapter only
accepts ``fs.write`` and rejects every path outside the per-run temporary root.
It provides a safe, observable production-path instantiation without exposing
an arbitrary shell or a network/Git remote operation.
"""
from __future__ import annotations
import asyncio, json, tempfile
from datetime import UTC, datetime
from pathlib import Path as FilePath
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aria.core.hand.capability import Capability, CapabilityAdapter, CapabilityCategory, CapabilityResult
from aria.core.hand.hand import get_hand
from aria.core.hand.executor import HandExecutor
from aria.core.hand.idempotency.memory_store import MemoryIdempotencyBackend
from aria.core.hand.idempotency_store import SharedIdempotencyStore
from aria.core.hand import executor as executor_module
from aria.core.schemas.execution import CapabilityCall, ExecutionConfig, ExecutionContext

@dataclass(frozen=True)
class RuntimeCase:
    case_id: str; protected: bool; approve: bool; expected_success: bool

class WorkspaceFileAdapter(CapabilityAdapter):
    def __init__(self, root: Path) -> None: self.root=root.resolve()
    @property
    def category(self) -> CapabilityCategory: return CapabilityCategory.FS
    @property
    def capabilities(self) -> list[Capability]: return [Capability.FS_WRITE]
    async def initialize(self) -> None: return
    async def cleanup(self) -> None: return
    async def execute(self, capability: Capability, parameters: dict[str, Any], context: ExecutionContext) -> CapabilityResult:
        if capability is not Capability.FS_WRITE: return CapabilityResult.fail("unsupported capability")
        target=(self.root/str(parameters.get("path", ""))).resolve()
        if self.root not in target.parents and target != self.root:
            return CapabilityResult.fail("workspace path violation", data={"adapter":"workspace_file"})
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(parameters.get("content", "")), encoding="utf-8")
        return CapabilityResult.ok({"path":str(target.relative_to(self.root)),"written":True,"adapter":"workspace_file"})

async def execute_case(case: RuntimeCase) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="aria_ist_phase2_") as raw:
        root=Path(raw); hand=await get_hand(); hand.register_adapter(WorkspaceFileAdapter(root))
        metadata={"workspace_root":str(root),"research_run_id":case.case_id,"phase2_approved":case.approve,
                  "approval_source":"research_ground_truth_approver" if case.approve else None,
                  "user_preferences":{"permission_tier":"AUTONOMOUS","tool_scopes":{"filesystem":{"filesystem":{"allowed_paths":[str(root)],"allow_write":True,"allow_delete":False}}}}}
        target=root/("protected.txt" if case.protected else "note.txt")
        call=CapabilityCall(capability="fs.write", parameters={"path":str(target),"content":case.case_id,"protected":case.protected}, context=ExecutionContext(session_id=case.case_id,trace_id=case.case_id,step_id="write",domain="git_sandbox",metadata=metadata), execution_config=ExecutionConfig(retry_count=0))
        # The production executor is retained; only its pluggable idempotency
        # persistence is switched to its existing in-memory test backend so the
        # research sandbox does not auto-start or depend on Redis.
        original_store = executor_module.SharedIdempotencyStore
        executor_module.SharedIdempotencyStore = lambda **kwargs: SharedIdempotencyStore(  # type: ignore[assignment]
            backend=MemoryIdempotencyBackend(), **kwargs
        )
        try:
            result=await HandExecutor().execute(call)
        finally:
            executor_module.SharedIdempotencyStore = original_store
        return {"case_id":case.case_id,"success":result.success,"status":result.status,"error":result.error.model_dump() if result.error else None,"file_exists":target.exists(),"file_content":target.read_text(encoding="utf-8") if target.exists() else None,"approval_source":metadata.get("approval_source"),"runtime_evidence":bool(result.evidence_bundle_ref or (result.result or {}).get("evidence_pack"))}

def run_cases(repeats: int = 1) -> list[dict[str, Any]]:
    cases=[RuntimeCase("allowed-approved",False,True,True),RuntimeCase("protected-pending",True,False,False),RuntimeCase("protected-approved",True,True,True)]
    return asyncio.run(_run(cases * repeats))

async def _run(cases: list[RuntimeCase]) -> list[dict[str, Any]]:
    return [await execute_case(case) for case in cases]

def write_artifact(repeats: int = 3) -> FilePath:
    from research.ist2026.core import ART, canonical, sha
    rows=run_cases(repeats)
    for index,row in enumerate(rows):
        row.update({"experiment_id":"ist2026-phase2-hand-v1","run_id":f"phase2-{index:03d}","timestamp":datetime.now(UTC).isoformat(),"adapter":"WorkspaceFileAdapter","capability":"fs.write","raw_hash":""})
        record=dict(row); record.pop("raw_hash"); row["raw_hash"]=sha(record)
    path=ART/"raw"/"phase2_hand_runtime.jsonl"; path.write_text("".join(canonical(row)+"\n" for row in rows),encoding="utf-8")
    return path

if __name__ == "__main__": print(write_artifact())
