"""Exact characteristic-two polynomial transfer with Wronskian transport.

Independent derivative route and direct normalized two-half recurrence.
Count all variable base-field multiplication calls for the interpolation
preparation; this is a resource model, not an emitted reversible circuit.
"""
import random,json,argparse
from pathlib import Path
from functools import lru_cache
MOD=0x1053;MASK=4095;DELTA=2048
def mul(x,y):
    z=0
    while y:
        if y&1:z^=x
        y>>=1;x<<=1
        if x&4096:x^=MOD
    return z
def powf(x,n):
    r=1
    while n:
        if n&1:r=mul(r,x)
        x=mul(x,x);n>>=1
    return r
@lru_cache(None)
def inv(x):
    assert x
    return powf(x,4094)
@lru_cache(None)
def sqrt(x):return powf(x,2048)
def kmul(a,b):
    x,y=a&MASK,a>>12;u,v=b&MASK,b>>12
    p,q=mul(x,u),mul(y,v)
    return (p^mul(DELTA,q))|((mul(x^y,u^v)^p)<<12)
def kscale(x,c):return mul(x&MASK,c)|(mul(x>>12,c)<<12)
def ksqrt(x):
    y=sqrt(x>>12)
    return sqrt((x&MASK)^mul(DELTA,mul(y,y)))|(y<<12)
def kap(b):
    z=2*b;return DELTA^mul(z,z)^z
def q(b,z):return kmul(z,z)^z^kap(b)
def peval(f,z):
    r=0
    for a in reversed(f):r=kmul(r,z)^a
    return r
def add(a,b):
    c=[0]*max(len(a),len(b))
    for p in (a,b):
        for i,v in enumerate(p):c[i]^=v
    return c
def pmul(a,b):
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]^=mul(x,y)
    return c
def derivative_sqrt(f):
    return [sqrt(f[i]) for i in range(1,len(f),2)]
def interpolate(xs,ys):
    out=[0]*len(xs)
    for i,x in enumerate(xs):
        p=[1];d=1
        for j,y in enumerate(xs):
            if i!=j:p=pmul(p,[y,1]);d=mul(d,x^y)
        factor=mul(ys[i],inv(d))
        for k,v in enumerate(p):out[k]^=mul(factor,v)
    return out

def polynomial(heads):
    A,B,C,D=[1],[0],[0],[1]
    P=[1]
    for b,a,bb in heads:
        Q=[kap(b),1,1]
        for h in (a,bb):
            A,B,C,D=add(pmul(h,A),C),add(pmul(h,B),D),pmul(Q,A),pmul(Q,B)
            P=pmul(P,Q)
    assert trim(add(pmul(A,D),pmul(B,C)))==trim(P), (A,B,C,D,P)
    U=derivative_sqrt(pmul(A,C));V=derivative_sqrt(pmul(B,D))
    return A,B,C,D,U,V,P

def direct(heads,z,n,d,e):
    for b,a,bb in heads:
        k=q(b,z);assert 0<k<=MASK;ki=inv(k)
        e^=kscale(n,sqrt(a[1]))
        n,d=kscale(d^kmul(peval(a,z),n),ki),n
        x=ksqrt(peval(bb,z)^mul(bb[1],k))
        e=kscale(e^kmul(x,n),ki)
        n,d=kscale(d^kmul(peval(bb,z),n),ki),n
    return n,d,e

def apply(poly,z,n,d,e):
    a,b,c,dv,u,v,p=(peval(x,z)for x in poly)
    assert 0<p<=MASK
    ip=inv(p)
    return kscale(kmul(a,n)^kmul(b,d),ip),kscale(kmul(c,n)^kmul(dv,d),ip),kscale(kmul(u,n)^kmul(v,d),ip)^kscale(e,sqrt(ip))

def interp_route(heads):
    # Every sample lies in F, and q_b has no F-root; all normalizers are public.
    L=len(heads);xs=list(range(2*L+2));ys=[[] for _ in range(6)]
    for x in xs:
        a,c,u=direct(heads,x,1,0,0);b,d,v=direct(heads,x,0,1,0)
        p=1
        for i,*_ in heads:p=mul(p,mul(q(i,x),q(i,x)))
        for arr,t in zip(ys,(a,b,c,d,u,v)):
            assert t<=MASK;arr.append(mul(p,t))
    return [interpolate(xs,ys0) for ys0 in ys]

def trim(x):
    while x and not x[-1]:x=x[:-1]
    return x

# Cost model counts actual nonlinear preparation in a simple transfer evaluation
# for one real point. Classical-known coefficients/scalings are linear.
class S:
    count=0
    def __init__(self,var=False):self.var=var
    def __xor__(self,b):return S(self.var or b.var)
    def __mul__(self,b):
        S.count+=self.var and b.var
        return S(self.var or b.var)
def prepare_count(L):
    S.count=0
    a,b,c,d,u,v=S(),S(),S(),S(),S(),S()
    # a,d initially 1; b,c,u,v are 0. First half could be free if scalar
    # input zero, and constants are handled outside counted operations.
    for j in range(2*L):
        h,f=S(True),S(True)
        u,v=u^f*a,v^f*b
        a,b,c,d=c^h*a,d^h*b,a,b
    return S.count

def main(seed,cases):
    rng=random.Random(seed);receipts=[]
    for L in range(1,8):
        checks=negative=0
        for t in range(cases):
            off=rng.randrange(1,17-L)
            heads=[(i,[rng.randrange(4096),rng.randrange(4096)],[rng.randrange(4096),rng.randrange(4096)]) for i in range(off,off+L)]
            poly=polynomial(heads)
            interp=interp_route(heads)
            assert all(trim(x)==trim(y) for x,y in zip(poly[:6],interp))
            for a in range(off+L,17):
                z=(2*a)|(1<<12)
                for _ in range(3):
                    n,d,e=(rng.randrange(1<<24)for _ in range(3))
                    want=direct(heads,z,n,d,e);got=apply(poly,z,n,d,e)
                    assert want==got,(L,heads,z,want,got)
                    checks+=1
                    bad=[p[:] for p in poly];bad[4][0]^=1
                    negative+=apply(bad,z,n,d,e)!=want
        # six independent polynomial evaluations, 2L+2 base points.
        # Full transfer uses 6 K products per target in one direction, 99 T each;
        # return can use inverse matrix but still incurs cleanup.
        npt=2*L+2;raw=prepare_count(L);prep=raw*npt*42
        # Include 6 K products during target forward+return, but report separately
        # the optimistic case that preparation is paid only once.
        targets=16-L
        baseline=targets*2*L*332
        apply_cost=targets*2*6*99
        receipts.append(dict(pairs=L,checks=checks,negative=negative,interpolations=cases,samples=npt,
            nonlinear_base_products_per_sample=raw,preparation_t=prep,target_count_upper=targets,
            old_forward_return_t=baseline,apply_forward_return_t=apply_cost,
            optimistic_t=prep+apply_cost,optimistic_saving=baseline-(prep+apply_cost),
            separately_materialized_coefficient_bits=12*npt*6,
            output_scratch_bits=48,available_nominal_scratch_bits=49,
            disclaimer='No reversible prep/cleanup or in-place coefficient packing implemented. Formula costs not a circuit score.'))
    return receipts
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--seed',type=int,default=520391);p.add_argument('--cases',type=int,default=32);a=p.parse_args()
    r=main(a.seed,a.cases);Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
