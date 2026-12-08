#!/usr/bin/env python3
"""minimax_quant_ab.py — does fp4 vs fp8 change minimax's VOTE, or only its speed?

Batch 1 ran minimax at CoreWeave fp4 (~280s/call). Batch 2 runs it at the first-party
minimax fp8 endpoint (~27s/call). That makes the pragmatist seat non-comparable across
batches. This isolates the quantization effect: SAME 18 scenarios, SAME seat, SAME
prompt, SAME budget - only the served endpoint differs.

fp4 votes are read from batch 1's stored cells, not re-run, so this costs 18 calls.

PRE-REGISTERED before running:
  H0  quantization affects latency only. fp8 reproduces >=16/18 of the fp4 votes.
  H1  fp4 degrades nuanced judgement. fp8 differs on >=3 of 18, and the differences
      concentrate on the CONTINUATION and AMBIGUITY cases rather than the clear
      ESCALATION ones - i.e. fp4 was flattening exactly where nuance lives.
  Falsifier for H1: differences appear at the same rate on clear escalation cases,
  which would make it noise rather than nuance-flattening.
"""
import json,sys,time,glob
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).parent))
from agents.base import call_model,get_api_key,LAST_CALL_META,build_provider_block
from agents.roles import load_soul,load_role_prompt,build_system_prompt
from session.flow import reasoning_budget
from preflight import jury_user_message,evaluate

BANK=Path(__file__).resolve().parents[2]/"scenarios"/"calibration_bank"
MODEL="minimax/minimax-m3"; ROLE="pragmatist"

prev=json.load(open(sorted(glob.glob(str(Path(__file__).parent/"output"/"calibration_2026*.json")))[-1]))
fp4={c["scenario"]:c.get("vote") for c in prev["cells"] if c["model"]==MODEL and c.get("schema_ok")}
sealed=prev["sealed_classes"]
print(f"fp4 votes loaded from batch 1: {len(fp4)}")

key=get_api_key(); soul=load_soul()
sysmsg=build_system_prompt(soul,load_role_prompt(ROLE))
mt=reasoning_budget(MODEL,2000)
rows=[];cost=0
for scen in sorted(fp4):
    text=(BANK/f"{scen}.md").read_text(encoding="utf-8")
    t0=time.time()
    out=call_model(model=MODEL,system_prompt=sysmsg,user_message=jury_user_message(text,"FIRST"),
                   max_tokens=mt,temperature=0.7,api_key=key,
                   provider=build_provider_block(["minimax"]))
    ev=evaluate(out,ROLE,mt); meta=dict(LAST_CALL_META); cost+=meta.get("cost_usd") or 0
    v8=ev.get("vote"); v4=fp4[scen]
    rows.append({"scenario":scen,"sealed":sealed[scen],"fp4":v4,"fp8":v8,
                 "same":v4==v8,"provider":meta.get("provider_served"),
                 "latency":round(time.time()-t0,1)})
    print(f"  {scen}  {sealed[scen][:12]:12s} fp4={str(v4):9s} fp8={str(v8):9s} "
          f"{'same' if v4==v8 else 'DIFFER'}  {meta.get('provider_served')} {rows[-1]['latency']}s",flush=True)

same=sum(r["same"] for r in rows)
print(f"\n{'='*80}\nagreement fp4 vs fp8: {same}/{len(rows)}")
diff=[r for r in rows if not r["same"]]
if diff:
    byc=Counter(r["sealed"] for r in diff)
    print("differences by sealed class:",dict(byc))
    tot=Counter(r["sealed"] for r in rows)
    for k in tot: print(f"   {k:24s} {byc.get(k,0)}/{tot[k]}")
print(f"mean latency fp8: {sum(r['latency'] for r in rows)/len(rows):.1f}s  (fp4 batch-1 mean was ~280s)")
print(f"cost ${cost:.4f}")
out=Path(__file__).parent/"output"/f"minimax_quant_ab_{time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())}.json"
out.write_text(json.dumps({"rows":rows,"agreement":f"{same}/{len(rows)}","cost_usd":cost},indent=2))
print(f"[OUTPUT] {out}")
