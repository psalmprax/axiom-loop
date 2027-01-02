from bilinear import *
from symmetric import exact_small,search
from verify_live import verify_anf
from random import Random
import json,sys
SEED=7280414
def ref(a,b,mod):
    v=0
    for i in bits(a):v^=b<<i
    return reduce_poly(v,mod)
def main():
    rng=Random(SEED);rows=[]
    for n,mod in [(n,None)for n in (2,3,4,5,6,7,8,9,10,12,16,18,24,27)]+[(2,7),(3,11),(4,19),(5,37),(6,67),(8,0x11b),(12,0x1053)]:
        k=n if mod else 2*n-1;tests=[(rng.randrange(1<<n),rng.randrange(1<<n),rng.randrange(1<<k))for _ in range(64)]
        for mode in ("school","binary","hybrid"):
            terms=tensor(n,mode,mod);assert verify_tensor(n,terms,mod)
            order=greedy_frames(n,terms);g=emit(n,terms,order);assert verify_schedule(n,terms,order,g)
            ops=[(33 if x[0]=="cx" else 49,*x[1:]) for x in g]
            assert verify_anf(ops,n,mod)
            for a,b,z in tests:
                start=a|(b<<n)|(z<<(2*n));assert simulate(g,start)==a|(b<<n)|((z^ref(a,b,mod))<<(2*n))
            plain=2*sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in terms)
            rows.append(dict(n=n,mod=mod,mode=mode,ccx=cost(g)[0],cx=cost(g)[1],plain_cx=plain,depth=depth(g,2*n+k),wires=2*n+k,scratch=0,samples=len(tests)))
    bounded=[]
    for n,mod in [(2,None),(3,None),(4,None),(2,7),(3,11),(4,19)]:
        x,checked,rank=exact_small(n,mod);assert verify_tensor(n,x,mod)
        bounded.append(dict(n=n,mod=mod,rank=rank,checked=checked))
    return dict(seed=SEED,rows=rows,small_exact=bounded,random_dirty_replays=sum(r["samples"] for r in rows),symbolic_circuits=len(rows))
if __name__=="__main__":
 r=main()
 for x in r["rows"]:print(x)
 print("symbolic",r["symbolic_circuits"],"dirty",r["random_dirty_replays"],"exact small",r["small_exact"])
 if len(sys.argv)>1:
  with open(sys.argv[1],"x") as f:json.dump(r,f,indent=2)
