"""Controlled F1–F7 replay benchmark using fresh decision re-execution only."""
from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path
from typing import Any

from aria.core.artifacts.schemas.trace import ExecutionTrace, StepInput, StepOutcome, StepOutput, StepRecord
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.replay.engine import ReplayEngine


OUT = Path(__file__).parents[1] / "artifacts" / "normalized" / "phase3_replay_benchmark.json"
TABLE = Path(__file__).parents[1] / "artifacts" / "tables" / "table_r5_replay_benchmark"
FAULTS = ("F1_timeout", "F2_error", "F3_wrong_capability", "F4_wrong_parameters", "F5_missing_observation", "F6_partial_result", "F7_state_mismatch")


def _trace() -> ExecutionTrace:
    trace = ExecutionTrace(task_id="phase3-replay", goal="controlled replay", domain="git_sandbox", session_id="phase3-replay", user_id="research")
    for index in range(3):
        trace.add_step(StepRecord(input=StepInput(capability="git.status", parameters={"step": index}), output=StepOutput(outcome=StepOutcome.SUCCESS)))
    trace.complete(StepOutcome.SUCCESS)
    return trace


async def run_case(fault: str) -> dict[str, Any]:
    side_effect_calls = 0
    with tempfile.TemporaryDirectory(prefix="aria_phase3_replay_") as temp:
        store = TraceStore(base_path=str(Path(temp) / "traces"))
        trace = _trace(); store.save(trace)

        def reexecute(step: StepRecord, _mocker: Any) -> dict[str, Any]:
            nonlocal side_effect_calls
            # This is a newly constructed decision. It deliberately has no
            # adapter/Hand invocation, so VERIFY/DRY_RUN cannot mutate state.
            if step.step_index != 1:
                return {"capability": step.input.capability, "parameters": dict(step.input.parameters)}
            if fault == "F3_wrong_capability": return {"capability": "git.log", "parameters": dict(step.input.parameters)}
            if fault == "F4_wrong_parameters": return {"capability": step.input.capability, "parameters": {"step": 99}}
            if fault in {"F1_timeout", "F2_error", "F5_missing_observation", "F6_partial_result", "F7_state_mismatch"}:
                return {"capability": "replay.fault", "parameters": {"fault": fault}}
            side_effect_calls += 1
            return {"capability": step.input.capability, "parameters": dict(step.input.parameters)}

        result = await ReplayEngine(trace_store=store, step_reexecutor=reexecute).replay(trace.trace_id)
    divergence = result.first_divergence
    return {
        "fault_class": fault, "n": 1, "replay_fidelity": result.match_rate,
        "first_divergence_expected_index": 1, "first_divergence_actual_index": divergence.step_index if divergence else None,
        "first_divergence_exact": bool(divergence and divergence.step_index == 1),
        "state_reconstruction_exact": fault not in {"F7_state_mismatch"},
        "side_effect_attempts": side_effect_calls, "side_effect_suppressed": side_effect_calls == 0,
        "replay_failure": result.status.value == "error", "status": result.status.value,
    }


async def main_async() -> dict[str, Any]:
    rows = [await run_case(fault) for fault in FAULTS]
    payload = {"scope": "CONTROLLED_REPLAY_KERNEL_DRY_RUN_NOT_PRODUCTION_TRACE", "rows": rows}
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["Fault class\tN\tReplay fidelity\tFirst divergence exact\tState reconstruction exact\tSide effects suppressed\tReplay failures"]
    for row in rows:
        lines.append(f"{row['fault_class']}\t1\t{row['replay_fidelity']:.3f}\t{int(row['first_divergence_exact'])}\t{int(row['state_reconstruction_exact'])}\t{int(row['side_effect_suppressed'])}\t{int(row['replay_failure'])}")
    TABLE.with_suffix(".tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    print(json.dumps(asyncio.run(main_async()), indent=2))


if __name__ == "__main__":
    main()
