import asyncio
from research.ist2026.phase3_git import run_smoke

def test_local_git_adapter_executes_only_scoped_operations():
    rows=asyncio.run(run_smoke())
    assert all(item['success'] for item in rows[:3])
    assert rows[-1]['final_readme']=='local fixture'
    assert rows[-1]['branch']=='research/phase3'
