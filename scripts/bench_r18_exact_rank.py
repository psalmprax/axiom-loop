"""Bit-for-bit rank acceleration controls, no deadline nondeterminism."""
import json,statistics,time
from pathlib import Path
from bench_r18_cpu_ood import tasks,cpu
from axiom_loop.investigation.bridge import engine,propose
def run(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 panels=[('development',tasks(583201,32,None)),('rotate',tasks(583202,32,23)),('difference',tasks(583203,32,21))]
 result={}
 with engine() as exe:
  for name,cases in panels:
   timings={7:[],10:[]};first={};counts={}
   for rep in range(3):
    for mode in ([7,10] if rep%2==0 else [10,7]):
     t=cpu();rows=[]
     for d in (8,14):
      c=[x for x in cases if x[6]==d]
      for i in range(0,len(c),8):
       rows.extend(propose(exe,[(x[0],x[1]) for x in c[i:i+8]],width=192,depth=d,budget=192*24*d+24000,mode=mode))
     timings[mode].append(cpu()-t)
     if mode in first:assert rows==first[mode]
     else:first[mode]=rows
   assert first[7]==first[10],name
   for mode,rows in first.items():counts[mode]={'steps':sum(r['steps']for r in rows),'joins':sum(r['joins']for r in rows),'fits':sum(len(r['fits'])for r in rows)}
   med={k:statistics.median(v) for k,v in timings.items()}
   result[name]={'tasks':len(cases),'exact_equal':True,'steps_joins_fits':counts,'cpu_samples_us':timings,'median_cpu_us':med,'speedup':med[7]/med[10]}
   print(name,result[name],flush=True)
 (out/'receipt.json').write_text(json.dumps({'scope':'exact deterministic output equivalence; measured CPU on actual bridge and pinned independent DSL inputs; no default promotion','panels':result},indent=2)+'\n')
if __name__=='__main__':
 import sys;run(sys.argv[1])
