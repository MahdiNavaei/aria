import json, pathlib
root = pathlib.Path(r"d:/Projects/WorkFinder/Docs/Persian/QA/report/Phase-07-RealWorld/artifacts/runs/phase7-20260223T230754Z/scenario-02-digikala")
bridge = json.loads((root / 'runtime/scenario2_web_agent_bridge_overrides.json').read_text(encoding='utf-8'))
print('phase7_digikala_candidate_extraction_replay')
print('bridge_entries', len(bridge))
for i, e in enumerate(bridge):
    print(f'ENTRY {i} candidate_url={e.get("candidate_url")}')
    for s in e.get('steps', []):
        if s.get('action') in ('search_query','snapshot_after_search','extract_snapshot_rows','navigate_candidate'):
            print(' ', s.get('action'), 'success=', s.get('success'), 'url=', s.get('url') or (s.get('meta') or {}).get('url'), 'title=', (s.get('title') or '')[:80], 'rows=', s.get('rows_found'))
shadow_html = (root / 'shadow/shadow_search_start.html').read_text(encoding='utf-8', errors='ignore')
print('shadow_has___NEXT_DATA__', '__NEXT_DATA__' in shadow_html)
print('shadow_empty___next', ('<div id="__next"></div>' in shadow_html) or ("<div id='__next'></div>" in shadow_html))
