"""Finite exact symmetric rank-one tensor cover search, GF(2).
No assertion of optimal general Toffoli synthesis.
"""
from bilinear import *
from random import Random
from itertools import combinations

def vector(n,mask):
    return sum(((mask>>i)&(mask>>j)&1)<<k for k,(i,j) in enumerate((i,j) for i in range(n) for j in range(i,n)))

def targets(n,mod):
    pairs=tuple((i,j) for i in range(n) for j in range(i,n))
    return tuple(sum(((reduce_poly(1<<(i+j),mod)>>k)&1)<<t for t,(i,j) in enumerate(pairs)) for k in range(n if mod else 2*n-1))

def eliminate(v,piv):
    coeff=0
    while v:
        j=v.bit_length()-1
        if j not in piv:break
        q,c=piv[j];v^=q;coeff^=c
    return v,coeff

def cover(n,masks,mod=None):
    piv={}
    for i,m in enumerate(masks):
        v,c=eliminate(vector(n,m),piv)
        if v:piv[v.bit_length()-1]=v,c^(1<<i)
    C=[0]*len(masks)
    for k,t in enumerate(targets(n,mod)):
        v,c=eliminate(t,piv)
        if v:return None
        for i in bits(c):C[i]|=1<<k
    return tuple((m,m,c) for m,c in zip(masks,C,strict=True) if c)

def griesmer(n):
    return sum((n+(1<<j)-1)//(1<<j) for j in range(n))

def exact_small(n,mod=None):
    """Enumerate all symmetric supports for n<=4, stop at first feasible size."""
    if not 1<=n<=4:raise ValueError("exact cap")
    # Griesmer bound applies to no-zero-divisor multiplication. For a general
    # quotient ring use the safe output-flattening rank lower bound instead.
    lo=griesmer(n) if mod is None else n
    checked=0
    for k in range(lo,1<<n):
        for masks in combinations(range(1,1<<n),k):
            checked+=1
            r=cover(n,masks,mod)
            if r is not None:
                assert verify_tensor(n,r,mod)
                return r,checked,k
    raise AssertionError("all symmetric vectors span")

def search(n,mod=None,seed=7014,trials=256):
    if not 1<=n<=7:raise ValueError("search cap")
    rng=Random(seed);baseline=tensor(n,"hybrid",mod)
    best=baseline
    def score(r):return len(r),sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in r),r
    universe=list(range(1,1<<n))
    for j in range(trials):
        # Greedy deletion in randomized order, or inject a few alternative
        # directions into incumbent support then prune.
        if j%2==0:masks=universe.copy()
        else:
            masks=sorted(set(a for a,_,_ in best)|set(rng.sample(universe,min(len(universe),4))))
        rng.shuffle(masks)
        for m in masks.copy():
            trial=[x for x in masks if x!=m]
            if cover(n,trial,mod) is not None:masks=trial
        r=cover(n,masks,mod)
        if r is not None and score(r)<score(best):
            assert verify_tensor(n,r,mod);best=r
    return best
