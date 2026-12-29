"""Exact symmetric rank-one coset exchange for GF(2^12) multiplication.

Input: an already verified 42-term tensor. Every candidate support is checked
on all 144 basis products. Escaping one new feature direction is exhaustive
as a candidate census; support minimization is bounded greedy, not a rank proof.
"""
from collections import defaultdict, Counter
from functools import reduce
from operator import xor
import argparse,json,random,time
from pathlib import Path

def mul(a,b):
    z=0
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a&4096:a^=0x1053
    return z

def outer(a):
    # Upper-triangular packed coordinates. Diagonal positions included.
    v=0;k=0
    for i in range(12):
        for j in range(i,12):
            v|=((a>>i&1)&(a>>j&1))<<k;k+=1
    return v

def solve_basis(items):
    b={}
    for k,v in enumerate(items):
        w=1<<k
        while v:
            h=v.bit_length()-1
            if h not in b:b[h]=v,w;break
            u,c=b[h];v^=u;w^=c
    return b

def reduce_coord(v,b):
    q=0;r=0
    while v:
        h=v.bit_length()-1
        if h in b:u,w=b[h];v^=u;q^=w
        else:r|=1<<h;v^=1<<h
    return r,q

def target():
    t=[0]*12;k=0
    for i in range(12):
        for j in range(i,12):
            v=mul(1<<i,1<<j)
            for z in range(12):t[z]|=((v>>z)&1)<<k
            k+=1
    return t

def verify(terms):
    return all(reduce(xor,(w for a,b,w in terms if a>>i&1 and b>>j&1),0)==mul(1<<i,1<<j) for i in range(12) for j in range(12))

def construct(support,vecs,t):
    b=solve_basis([vecs[a] for a in support]);ws=[0]*len(support)
    for z,v in enumerate(t):
        r,q=reduce_coord(v,b)
        if r:return None
        while q:
            h=(q&-q).bit_length()-1;q^=1<<h;ws[h]|=1<<z
    return [(a,a,w)for a,w in zip(support,ws)if w]

def main():
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('out',type=Path);p.add_argument('--trials',type=int,default=128);p.add_argument('--seed',type=int,default=51001);a=p.parse_args();start=time.monotonic();rng=random.Random(a.seed)
    inc=[tuple(r)for r in json.loads(a.baseline.read_text())];assert all(x==y for x,y,_ in inc) and verify(inc)
    vecs={i:outer(i)for i in range(1,4096)};baseline=[x for x,y,z in inc];b=solve_basis([vecs[x]for x in baseline]);t=target();assert all(not reduce_coord(x,b)[0]for x in t)
    cosets=defaultdict(list)
    for x,v in vecs.items():cosets[reduce_coord(v,b)[0]].append(x)
    core=cosets.pop(0);sizes=Counter(map(len,cosets.values()));best=inc;checks=0;attempts=Counter();improvements=[]
    # One new feature direction: all symmetric rank-one points in the augmented span are core union the coset.
    # Singletons cannot help because their unique nonzero quotient cannot sum to a target in the old span.
    for cos,extra in sorted(cosets.items(),key=lambda z:-len(z[1])):
        if len(extra)<2:continue
        support=core+extra;trials=a.trials if len(extra)>2 else max(4,a.trials//8)
        for j in range(trials):
            order=support[:];rng.shuffle(order)
            if j%3==0:order.sort(key=lambda x:x not in extra)
            cand=construct(order,vecs,t);checks+=1
            if cand is None:continue
            attempts[len(extra)]+=1
            if len(cand)<len(best):
                assert verify(cand);best=cand;improvements.append(dict(rank=len(best),coset=cos,extra=extra,trial=j));print('improved',improvements[-1],flush=True)
    assert verify(best)
    result=dict(baseline_rank=len(inc),baseline_span_dimension=len(b),same_span_rank_one=len(core),nonzero_cosets=len(cosets),coset_histogram=dict(sizes),construct_calls=checks,trial_counts=dict(attempts),best_rank=len(best),best_terms=best,exact_144_basis=True,improvements=improvements,seconds=time.monotonic()-start,scope='one-direction symmetric span escape; bounded support choice')
    a.out.write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='best_terms'})
if __name__=='__main__':main()
