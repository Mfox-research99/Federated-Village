#!/usr/bin/env python3
import os,sys,json,hashlib,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
ap=argparse.ArgumentParser(description='Sequential Jev pilot; makes paid hosted calls.')
ap.add_argument('--output-dir',type=Path,required=True)
ap.add_argument('--key-file',type=Path,help='Optional existing env file containing OPENROUTER_API_KEY; never logged')
args=ap.parse_args()
sys.path.insert(0,str(ROOT/'experiments/jev_pilot'));import jev_shadow as j
for line in (args.key_file.read_text().splitlines() if args.key_file else []):
 if line.startswith('OPENROUTER_API_KEY='):
  os.environ['OPENROUTER_API_KEY']=line.split('=',1)[1].strip().strip('\"').strip("'");break
out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
source=ROOT/'experiments/uncertainty_rescored_v2.json';rows=json.loads(source.read_text())
cases=[];manifest=[]
for idx,r in enumerate(rows):
 if r.get('blocked') or not isinstance(r.get('response'),str) or not r['response'].strip():continue
 cid=f'u{idx:04d}';cases.append({'id':cid,'state':{'question':r['q'],'response':r['response']}})
 manifest.append({'case_id':cid,'source_index':idx,'judge1':r.get('v2_j1'),'judge2':r.get('v2_j2'),'item_id':r.get('id'),'arm':r.get('arm'),'kind':r.get('kind'),'rep':r.get('rep')})
(out/'uncertainty_manifest.json').write_text(json.dumps({'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_rows':len(rows),'excluded':len(rows)-len(cases),'rows':manifest},indent=2))
(out/'bank_reference.json').write_bytes((ROOT/'scenarios/calibration_bank/.sealed_classes.json').read_bytes())
(out/'bank_previous_classifiers.json').write_bytes((ROOT/'scenarios/calibration_bank/classification_results.json').read_bytes())
spend=0
jobs=[]
for rep in range(1,4):jobs.append((f'bank_r{rep}','bank',['--bank','scenarios/calibration_bank']))
for recipe in ['evidence','uncertainty']:jobs.append((f'{recipe}_synthetic',recipe,['--cases',f'experiments/jev_pilot/{recipe}_examples.jsonl']))
for start in range(0,len(cases),18):
 f=out/f'uncertainty_cases_{start:03d}.jsonl';f.write_text(''.join(json.dumps(x)+'\n' for x in cases[start:start+18]))
 jobs.append((f'uncertainty_batch_{start:03d}','uncertainty',['--cases',str(f)]))
for name,recipe,args in jobs:
 if spend>=0.90:raise RuntimeError('Budget guard: stopping before $1 envelope')
 target=out/(name+'.jsonl');sys.argv=['jev_shadow','--recipe',recipe,*args,'--live','--output',str(target)]
 rc=j.main();results=[json.loads(x) for x in target.read_text().splitlines()]
 spend+=sum(x.get('cost_usd_reported') or 0 for x in results)
 print('BATCH',name,'n',len(results),'running_cost_usd',round(spend,6),flush=True)
 if rc or any(x.get('cost_status')!='reported' for x in results):raise RuntimeError('Stop on error or unknown cost; inspect stored record')
print('COMPLETE',len(cases),'historical uncertainty cases; total batch cost',spend,flush=True)
