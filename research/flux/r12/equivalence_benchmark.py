from equivalence import *
from random import Random
import json,sys
def main():
    rng=Random(2718039);rows=[]
    for n in range(2,13):
        for i in range(40):
            left=Linear(rng.randrange(1,1<<n),tuple(tuple(rng.randrange(1<<n) for _ in range(n)) for _ in A),rng.randrange(1,1<<n))
            while True:
                T=tuple(rng.randrange(1<<n) for _ in range(n))
                try:I=invert(T);break
                except ValueError:pass
            transformed=Linear(apply(left.initial,T),tuple(tuple(apply(apply(x,mat),T) for x in I) for mat in left.matrices),sum(parity(x&left.final)<<i for i,x in enumerate(I)))
            r=equivalent(left,transformed);assert r["status"]=="EQUIVALENT" and verify_equivalence(left,transformed,r)
            assert not verify_equivalence(left,transformed,{**r,"basis":()})
            # A single final-vector mutation is not necessarily observable.
            bad=Linear(transformed.initial,transformed.matrices,transformed.final^(1<<rng.randrange(n)))
            t=equivalent(left,bad);assert verify_equivalence(left,bad,t)
            # Direct exhaustive joint reachable-state oracle for small dimensions.
            if n<=6:
                seen={(left.initial,bad.initial)};todo=list(seen);distinct=False
                for x,y in todo:
                    distinct|=parity(x&left.final)!=parity(y&bad.final)
                    for a in A:
                        v=apply(x,left.matrices[a]),apply(y,bad.matrices[a])
                        if v not in seen:seen.add(v);todo.append(v)
                assert distinct==(t["status"]=="DISTINCT")
            rows.append(dict(n=n,equal_rank=r["rank"],mutated_status=t["status"],witness_length=None if t["witness"] is None else len(t["witness"]),exhaustive=n<=6))
    return dict(cases=len(rows),equivalent_verified=len(rows),mutated_distinct=sum(x["mutated_status"]=="DISTINCT" for x in rows),mutated_equivalent=sum(x["mutated_status"]=="EQUIVALENT" for x in rows),exhaustive_cross_checks=sum(x["exhaustive"] for x in rows),max_witness=max(x["witness_length"] or 0 for x in rows),rows=rows)
if __name__=="__main__":
 r=main();print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
