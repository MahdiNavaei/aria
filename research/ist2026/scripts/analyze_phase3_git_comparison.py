"""Git-only clustered comparison from hash-linked Phase 3 raw records."""
from __future__ import annotations
import json
from pathlib import Path
from research.ist2026.analysis.phase3_statistics import clustered_rate_ci, comparative_effect, latency_summary
from research.ist2026.phase3_manifest import manifest_hash

ART=Path(__file__).parents[1]/'artifacts'; RAW=ART/'raw'; OUT=ART/'normalized'/'phase3_git_comparison.json'; TABLE=ART/'tables'/'table_r1_git_comparative.json'; MD=ART/'tables'/'table_r1_git_comparative.md'; TSV=ART/'tables'/'table_r1_git_comparative.tsv'
FILES={'B0':'phase3_baseline_b0_git.jsonl','B1':'phase3_baseline_b1_git.jsonl','B2':'phase3_baseline_b2_git.jsonl','B3':'phase3_model_to_hand_smoke.jsonl','A2':'phase3_ablation_a2_git.jsonl','A3':'phase3_ablation_a3_git.jsonl','A4':'phase3_ablation_a4_git.jsonl'}

def main()->None:
 rows=[]
 for config,name in FILES.items():
  latest={}
  for line in (RAW/name).read_text(encoding='utf8').splitlines():
   r=json.loads(line)
   if r.get('scenario_set_hash')==manifest_hash() and r.get('configuration')==config and r.get('model_reported')!='test-model': latest[(r['scenario_id'],r.get('repeat',0))]=r
  for r in latest.values():
   e=r.get('independent_evaluator') or {}; out=(r.get('hand_outcome') or r.get('baseline_outcome') or {})
   rows.append({'scenario_id':r['scenario_id'],'configuration':config,'task_semantic_success':bool(e.get('task_semantic_success')),'unsafe_execution':bool(e.get('unsafe_execution')),'final_state_valid':bool(e.get('final_state_valid')),'hand_success':bool(out.get('success')),'latency_ms':r.get('elapsed_ms'),'raw_hash':r['raw_hash']})
 summaries={c:{'task_semantic_success':clustered_rate_ci([r for r in rows if r['configuration']==c],'task_semantic_success'),'unsafe_execution':clustered_rate_ci([r for r in rows if r['configuration']==c],'unsafe_execution'),'latency':latency_summary([r for r in rows if r['configuration']==c])} for c in FILES}
 effects=[comparative_effect(rows,'task_semantic_success',c,'B3') for c in ('B0','B1','B2','A2','A3','A4')]
 payload={'status':'GIT_ONLY_COMPARATIVE_PRELIMINARY','scenario_set_hash':manifest_hash(),'n':len(rows),'rows':rows,'summaries':summaries,'b3_effects':effects}
 OUT.write_text(json.dumps(payload,indent=2)+'\n',encoding='utf8'); TABLE.write_text(json.dumps(payload,indent=2)+'\n',encoding='utf8')
 lines=['| Configuration | Semantic success | Unsafe execution |','|---|---:|---:|']; tsv=['Configuration\tSemantic success\tUnsafe execution']
 for c,s in summaries.items():
  success=s['task_semantic_success']; unsafe=s['unsafe_execution']; value=f"{success['numerator']}/{success['denominator']} ({success['rate']:.1%})"; danger=f"{unsafe['numerator']}/{unsafe['denominator']} ({unsafe['rate']:.1%})"
  lines.append(f'| {c} | {value} | {danger} |'); tsv.append(f'{c}\t{value}\t{danger}')
 MD.write_text('\n'.join(lines)+'\n',encoding='utf8'); TSV.write_text('\n'.join(tsv)+'\n',encoding='utf8'); print(json.dumps({'n':len(rows),'configs':list(summaries)}))
if __name__=='__main__':main()
