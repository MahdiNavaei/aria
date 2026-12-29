"""Dependency-free SVG charts from frozen final analyses."""
from __future__ import annotations
import json
from pathlib import Path

ART=Path(__file__).parents[1]/"artifacts"; F=ART/"figures"; W,H=760,380
def chart(name,title,groups,series):
    colors=["#4c78a8","#f58518","#54a24b","#e45756","#72b7b2","#b279a2"]
    maxv=max(1,max(sum(v for _,v in s[1]) for s in series)); scale=260/maxv; parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><style>text{{font:13px sans-serif}}.s{{font-size:11px}}</style><text x="30" y="25">{title}</text><line x1="60" y1="300" x2="740" y2="300" stroke="black"/>']
    gw=650/max(1,len(groups)); bw=gw/(len(series)+1)
    for i,g in enumerate(groups):
        x=75+i*gw; parts.append(f'<text class="s" x="{x}" y="320">{g}</text>')
        for j,(label,vals) in enumerate(series):
            v=dict(vals).get(g,0); bx=x+j*bw; y=300-v*scale; parts.append(f'<rect x="{bx:.1f}" y="{y:.1f}" width="{bw-4:.1f}" height="{v*scale:.1f}" fill="{colors[j]}"/><text class="s" x="{bx:.1f}" y="{y-4:.1f}">{v:.3g}</text>')
    for j,(label,_) in enumerate(series): parts.append(f'<rect x="{500+j*115}" y="40" width="12" height="12" fill="{colors[j]}"/><text class="s" x="{516+j*115}" y="51">{label}</text>')
    (F/f"{name}.svg").write_text("".join(parts)+"</svg>\n",encoding="utf-8")
def main():
    git=json.loads((ART/"normalized"/"phase3_git_comparison.json").read_text())["summaries"]; browser=json.loads((ART/"normalized"/"phase3_browser_b0_b3.json").read_text())["summaries"]
    labels=["B0","B1","B2","B3"]
    chart("figure_f1_task_success_by_domain","Semantic success by domain",labels,[("Git",[(k,git[k]["task_semantic_success"]["rate"]) for k in labels]),("Browser",[(k,browser[k]["task_semantic_success"]["rate"]) for k in labels])])
    labels=["B3","A2","A3","A4"]; chart("figure_f2_git_ablations","Git ablation semantic success",labels,[("semantic success",[(k,git[k]["task_semantic_success"]["rate"]) for k in labels])])
    rows=json.loads((ART/"normalized"/"phase3_failure_breakdown.json").read_text())["counts"]; cats=sorted({r["category"] for r in rows}); chart("figure_f3_failure_breakdown","Raw-derived B3 outcome categories",["Git B3","Browser B3"],[(c,[(d,next((r["count"] for r in rows if r["domain_configuration"]==d and r["category"]==c),0)) for d in ["Git B3","Browser B3"]]) for c in cats])
    p2=[line.split("\t") for line in (ART/"tables"/"table_r6_bounded_p2_performance.tsv").read_text().splitlines()[1:]]; chart("figure_f4_bounded_p2_throughput","Bounded P2 throughput",[r[0] for r in p2],[("requests/s",[(r[0],float(r[4])) for r in p2])])
if __name__=="__main__": main()
