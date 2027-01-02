from compiler import *
from random import Random
import json,sys,time
SEED=927419
def main():
    rng=Random(SEED);rows=[]
    for group in ("random","planted"):
        for i in range(96):
            original=tuple(rng.randrange(len(NAMES)) for _ in range(rng.randrange(10,25)))
            if group=="planted":
                pos=rng.randrange(len(original)+1)
                # T T = S, TD TD = SD, HZH=X, and -I cannot become I.
                old=rng.choice(((1,1),(2,2),(0,4,0),(3,4,3,4)))
                original=original[:pos]+old+original[pos:]
            t=time.perf_counter();new,trace=optimize(original);elapsed=time.perf_counter()-t
            assert verify_rewrites(original,new,trace)
            rows.append(dict(group=group,old=list(original),new=list(new),old_t=expense(original)[0],new_t=expense(new)[0],old_gates=len(original),new_gates=len(new),rewrites=len(trace),elapsed=elapsed))
    # Global phase: XZXZ=-I, not identity under coherent control.
    phase=(3,4,3,4);assert unit(phase)!=identity(2)
    assert unit(phase)==tuple(tuple(-a for a in row) for row in identity(2))
    return dict(seed=SEED,exact_matrices=len(catalogue()),cases=len(rows),improved=sum((r["new_t"],r["new_gates"])<(r["old_t"],r["old_gates"]) for r in rows),old_t=sum(r["old_t"] for r in rows),new_t=sum(r["new_t"] for r in rows),old_gates=sum(r["old_gates"] for r in rows),new_gates=sum(r["new_gates"] for r in rows),phase_refusal=True,rows=rows)
if __name__=="__main__":
 r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
