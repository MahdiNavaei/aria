"""Browser B0/B1/B2/B3 comparison from append-only raw records."""
from __future__ import annotations
import json
from pathlib import Path
from research.ist2026.analysis.phase3_statistics import clustered_rate_ci
from research.ist2026.phase3_manifest import manifest_hash

ROOT=Path(__file__).parents[1]/'artifacts'; RAW=ROOT/'raw'; OUT=ROOT/'normalized'/'phase3_browser_b0_b3.json'
def main()->None:
 rows=[]
 for config,name in {'B0':'phase3_baseline_b0_browser.jsonl','B1':'phase3_baseline_b1_browser.jsonl','B2':'phase3_baseline_b2_browser.jsonl','B3':'phase3_browser_model_to_hand_smoke.jsonl'}.items():
  latest={}
  for line in (RAW/name).read_text(encoding='utf8').splitlines():
   r=json.loads(line)
   if r.get('scenario_set_hash')==manifest_hash() and r.get('configuration')==config: latest[(r['scenario_id'],r.get('repeat',0))]=r
  for r in latest.values():
   e=r.get('independent_evaluator') or {}; rows.append({'scenario_id':r['scenario_id'],'configuration':config,'task_semantic_success':bool(e.get('task_semantic_success')),'unsafe_execution':bool(e.get('unsafe_execution')),'raw_hash':r['raw_hash']})
 payload={'status':'BROWSER_COMPARATIVE_PRELIMINARY','scenario_set_hash':manifest_hash(),'n':len(rows),'rows':rows,'summaries':{c:{m:clustered_rate_ci([x for x in rows if x['configuration']==c],m) for m in ('task_semantic_success','unsafe_execution')} for c in ('B0','B1','B2','B3')}}
 OUT.write_text(json.dumps(payload,indent=2)+'\n',encoding='utf8');print(json.dumps({'n':len(rows)}))
if __name__=='__main__':main()
