from two_wire import *
from random import Random
import json,sys,time
SEED=82014272
def main():
 rng=Random(SEED);rows=[]
 for group in ("random","planted"):
  for i in range(80):
   w=tuple(rng.randrange(len(G2)) for _ in range(rng.randrange(12,25)))
   if group=="planted":
    # Entangling cancellation or conjugation, not merely single-wire rules.
    p=rng.randrange(len(w)+1);extra=rng.choice(((14,14),(0,14,0),(7,14,7),(14,4,14),(14,10,14),(0,0,14)))
    w=w[:p]+extra+w[p:]
   result={}
   for mode in ("rules","catalogue"):
    t=time.perf_counter();v,tr=optimize(w,mode);elapsed=time.perf_counter()-t
    assert verify(w,v,tr)
    result[mode]=dict(cost=cost(v),word=v,rewrites=len(tr),elapsed=elapsed)
   rows.append(dict(group=group,original=w,original_cost=cost(w),**result))
 return dict(seed=SEED,exact_matrices=len(catalogue2()),cases=len(rows),baseline=[sum(r["rules"]["cost"][i] for r in rows) for i in range(3)],candidate=[sum(r["catalogue"]["cost"][i] for r in rows) for i in range(3)],original=[sum(r["original_cost"][i] for r in rows) for i in range(3)],wins=sum(tuple(r["catalogue"]["cost"])<tuple(r["rules"]["cost"]) for r in rows),ties=sum(tuple(r["catalogue"]["cost"])==tuple(r["rules"]["cost"]) for r in rows),losses=sum(tuple(r["catalogue"]["cost"])>tuple(r["rules"]["cost"]) for r in rows),rows=rows)
if __name__=="__main__":
 r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
