"""Exact bounded CCX-cost DP over dyadic-like interval splits, no extra wires.
Uses existing recursive tensor circuit and chooses split by rank42 term count.
"""
from functools import lru_cache
from pathlib import Path
import json
import native_recursive_tensor as R
import native_frobenius as P
def pairs_count(r,I,S,J,lo,hi):
    p=1<<r
    return sum(max(0,min(I,(k-S)//p)-max(1,(k-S-J)//p+1)+1)for k in range(lo,hi+1))
def cost_batch(r,I,S,J,lo,hi):
    return min(pairs_count(r,I,S,J,lo,hi),(1<<r)*(I-1)+J)if I and J else 0
@lru_cache(None)
def hi_dp(r,n):
    if n<=1:return (0,0)
    best=None
    for J in range(1,n):
        I=(n-1)//(1<<r)
        # use translated interval L=1, H=n, mid=J+1.
        c=hi_dp(r,J)[0]+hi_dp(r,n-J)[0]+cost_batch(r,I,1,J,J+1,n)
        t=(c,J)
        if best is None or t<best:best=t
    return best
@lru_cache(None)
def out_dp(r,hi):
    if hi==0:return (0,0)
    best=None;p=1<<r
    for lo in range(hi//p+1,hi+1):
        I=(hi-1)//p;J=lo-1
        c=hi_dp(r,hi-lo+1)[0]+cost_batch(r,I,1,J,lo,hi)+out_dp(r,lo-1)[0]
        t=(c,lo)
        if best is None or t<best:best=t
    return best
def hi_plan(r,L,H):
    if H<=L:return
    _,J=hi_dp(r,H-L+1);mid=L+J
    yield from hi_plan(r,mid,H)
    I=(H-L)//(1<<r)
    if I and J:yield from R.scalar_or_batch(r,I,L,J,mid,H,'cross')
    yield from hi_plan(r,L,mid-1)
def plan(n,r):
    p=1<<r;hi=n-1
    while hi:
        _,lo=out_dp(r,hi);I=(hi-1)//p;J=lo-1
        yield from hi_plan(r,lo,hi)
        for k in range(lo,hi+1):
            if k%p==0:yield ('linear',r,k//p,0,k)
        if I and J:yield from R.scalar_or_batch(r,I,1,J,lo,hi,'base')
        hi=lo-1
if __name__=='__main__':
    root=Path(__file__).parent
    for n in (8,16,70):
        old=[o for r in P.powers_for(n)for o in R.plan(n,r)]
        new=[o for r in P.powers_for(n)for o in plan(n,r)]
        def c(op):return sum(0 if o[0]=='linear' else o[-1] if o[0]in('base','cross') else 1 for o in op)
        assert c(new)==sum(out_dp(r,n-1)[0]for r in P.powers_for(n))
        print('plan',n,c(old),c(new),flush=True)
        assert c(new)<=c(old)
        oldp=root/f'recursive-tensor-reciprocal-{n}.kmb'
        if oldp.exists():oldp.rename(root/f'recursive-tensor-baseline-{n}.kmb')
    R.plan=plan
    rows=[R.verify(n,s)for n,s in [(8,256),(16,192),(70,64)]]
    for n in (8,16,70):
        (root/f'recursive-tensor-reciprocal-{n}.kmb').rename(root/f'dp-tensor-reciprocal-{n}.kmb')
    (root/'native-dp-receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(rows,flush=True)
