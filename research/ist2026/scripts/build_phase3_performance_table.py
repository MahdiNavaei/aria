"""Render bounded P2 performance evidence without extrapolating beyond samples."""
from __future__ import annotations
import json
from pathlib import Path
ART=Path(__file__).parents[1]/"artifacts"
def main()->None:
 data=json.loads((ART/"normalized"/"phase3_p2_e2e.json").read_text(encoding="utf-8"))
 header=["Concurrency","Requests","Successes","Elapsed s","Throughput req/s","RSS delta bytes"]
 rows=[[str(x["concurrency"]),str(x["requests"]),str(x["successes"]),f'{x["elapsed_s"]:.3f}',f'{x["throughput_rps"]:.3f}',str(x["rss_bytes_delta"])] for x in data["batches"]]
 base=ART/"tables"/"table_r6_bounded_p2_performance"
 base.with_suffix(".tsv").write_text("\n".join(["\t".join(header)]+["\t".join(r) for r in rows])+"\n",encoding="utf-8")
 base.with_suffix(".md").write_text("\n".join(["| "+" | ".join(header)+" |","|"+"|".join("---:" for _ in header)+"|"]+["| "+" | ".join(r)+" |" for r in rows])+"\n",encoding="utf-8")
if __name__=="__main__": main()
