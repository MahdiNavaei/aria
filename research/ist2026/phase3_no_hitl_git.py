"""A2 shared Hand path with scripted HITL resume deliberately disabled."""
from __future__ import annotations
import asyncio
from pathlib import Path
from research.ist2026.phase3_experiment import run_git_scenario
from research.ist2026.phase3_manifest import SCENARIOS

RAW=Path(__file__).parent/'artifacts'/'raw'/'phase3_ablation_a2_git.jsonl'
async def main()->None:
 for s in SCENARIOS:
  if s['domain']=='git':
   for r in range(3): await run_git_scenario(s,repeat=r,configuration='A2',approve_hitl=False,raw_path=RAW)
if __name__=='__main__':asyncio.run(main())
