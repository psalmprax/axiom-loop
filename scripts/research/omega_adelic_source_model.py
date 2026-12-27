"""Finite shadow of the actual PrimesMatrixCondition, not all its axioms.
GF(2^d) matrix rank using APEDP's independent field multiplication.
For an F2-defined subspace S, (t S)^2=t^2 S. If S is not stable,
the condition with S fixed need not hold (explicit GF4 counterexample).
"""
from apedp_dyn.omega_field_isotopy_certificate import product
import random,json,argparse
from pathlib import Path
def gf_rank(a,p):
    a=[r.copy() for r in a];rank=0
    for j in range(len(a[0])):
        k=next((k for k in range(rank,len(a)) if a[k][j]),None)
        if k is None:continue
        a[k],a[rank]=a[rank],a[k];v=a[rank][j]
        # Eliminate without inversion, by multiplying a row by the nonzero pivot.
        for k in range(rank+1,len(a)):
            w=a[k][j]
            if w:a[k]=[product(v,x,p)^product(w,y,p) for x,y in zip(a[k],a[rank])]
        rank+=1
    return rank
def matmul(t,s,p):
    def dot(a,b):
        z=0
        for x,y in zip(a,b):z^=product(x,y,p)
        return z
    return [[dot(a,b) for b in zip(*s)] for a in t]
def check(t,s,p):
    ts=[[product(x,x,p) for x in r] for r in t]
    a=matmul(t,s,p);b=matmul(ts,s,p)
    return {'rank':gf_rank(a,p),'frobenius_rank':gf_rank(b,p),'image':a,'frobenius_image':b}
def study():
    rng=random.Random(741893);rows=[]
    for p in (7,11,19,67,4179):
        n=p.bit_length()-1
        for _ in range(12):
            t=[[rng.randrange(1<<n) for _ in range(5)] for _ in range(4)]
            s=[[rng.randrange(2) for _ in range(3)] for _ in range(5)]
            r=check(t,s,p)
            if r['rank']!=r['frobenius_rank'] or [[product(v,v,p) for v in x] for x in r['image']]!=r['frobenius_image']:raise ValueError('base-field reduction')
            rows.append([t,s,p,r])
    t=[[1,2]];s=[[2],[1]];r=check(t,s,7)
    if r['rank']!=0 or r['frobenius_rank']!=1:raise ValueError('expected counterexample')
    return {'base_field_models':rows,'extension_counterexample':[t,s,7,r]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args()
    a.out.write_text(json.dumps(study(),separators=(',',':'))+'\n')
