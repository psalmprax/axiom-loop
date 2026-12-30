"""Executable early-exit path: geometry not called on rejected cases."""
import sys,json,time,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];H=Path(__file__).parent;R12=H.parent;sys.path[:0]=[str(R12),str(ROOT/'shtuka-r10/llm'),str(ROOT/'shtuka-r9/llm'),str(ROOT/'shtuka-r8/llm')]
from load_archives import load_models,json_gz,R7
from latent_representation import compile_mul
from engine import compile_graph
from bench import selector
from r10 import all_probs
from geometry import routes,blend
from early import entropy,extra_calls

def execute(case,planner,by,models,ch,th):
 a=selector(case,planner,by,True);base=a['p'];n=0;used=ch!='r9' and entropy(base)>th
 if not used:return base,used,n
 P,n=all_probs(case,by);q,_=blend(routes(P,base),models,ch);return q,used,n

def main():
 fit=H/'frozen.json';assert hashlib.sha256(fit.read_bytes()).hexdigest()==(H/'frozen.sha256').read_text().strip();f=json.loads(fit.read_text());e=json.loads((H/'receipt.json').read_text());q12=json.loads((R12/'frozen.json').read_text());d=json_gz(R7/'development-and-frozen-receipt.json.gz');old=json_gz(R7/'heldout-receipt.json.gz');cf=json.loads((R12/'fresh-panel.json').read_text());result={'records':[],'note':'branch-coverage smoke test of actual archived models, not unbiased timing sample'}
 for i,(meta,m,k) in enumerate(load_models()):
  x=f['arms'][i];assert meta==x['identity'];by=compile_mul(k);compile_graph.cache_clear();planner=d['arms'][i]['planner'];A=e['arms'][i];attempts=[]
  for pn,cs in [('test',old['test']),('r12-fresh',cf)]:
   rp=next(p for p in A['panels'] if p['panel']==pn)['rows'];ids=[]
   for want in (False,True):
    z=next((j for j,x0 in enumerate(rp) if x0['geometry']==want),None)
    if z is not None:ids.append(z)
   for j in ids:
    t=time.perf_counter();q,used,n=execute(cs[j],planner,by,q12['arms'][i]['models'],x['chosen'],x['threshold']);taken=time.perf_counter()-t;r=rp[j];assert used==r['geometry'] and n==r['extra_calls'] and np.array_equal(q.argmax(1),r['prediction']);attempts.append({'panel':pn,'case':j,'geometry':bool(used),'additional_calls':n,'seconds':taken})
  result['records'].append({'identity':meta,'attempts':attempts});print(i,len(attempts),sum(z['geometry'] for z in attempts),flush=True)
 (H/'execute-receipt.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
