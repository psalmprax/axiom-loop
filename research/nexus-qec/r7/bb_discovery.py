"""Finite, non-neural BB code search. Translation and term-swap equivalence.

A and B are commuting convolution matrices on Z_l x Z_m. Hx=[A B],
Hz=[B^T A^T]. Translating A or B permutes data columns independently
and shifts the Z check rows; exchanging A and B exchanges the two halves.
Only connected codes with k>0 enter the frontier. Distance is certified by
complete low-weight enumeration, or explicitly marked as a lower bound.
"""
from functools import lru_cache
from itertools import combinations, product
from fractions import Fraction
import json
from time import process_time_ns
import argparse
import hashlib


def require(ok, label):
    if not ok:
        raise ValueError(label)


def reduce(v, basis):
    while v:
        top = v.bit_length()-1
        if top not in basis:
            break
        v ^= basis[top]
    return v


def echelon(rows):
    basis = {}
    for row in rows:
        rem = reduce(row,basis)
        if rem:
            basis[rem.bit_length()-1] = rem
    return basis


def shift(v,g,l,m):
    x,y = divmod(v,m)
    u,w = divmod(g,m)
    return ((x+u)%l)*m+(y+w)%m


def canon(a,l,m):
    return min(tuple(sorted(shift(v,g,l,m) for v in a)) for g in range(l*m))


def matrix(l,m,a,b):
    s = l*m
    require(len(set(a))==len(a) and len(set(b))==len(b)
            and all(0<=i<s for i in (*a,*b)), "invalid polynomials")
    def conv(t):
        return [sum(1<<shift(v,g,l,m) for v in t) for g in range(s)]
    def trans(rows):
        return [sum(((r>>j)&1)<<i for i,r in enumerate(rows)) for j in range(s)]
    A,B = conv(a),conv(b)
    return [x|(y<<s) for x,y in zip(A,B)], [x|(y<<s) for x,y in zip(trans(B),trans(A))]


def connected(rows,n):
    reached = 1
    while True:
        next_ = reached
        for row in rows:
            if row & reached:
                next_ |= row
        if next_ == reached:
            return reached == (1<<n)-1
        reached = next_


def distance(hx,hz,n,cap=6):
    """Minimum across both Pauli types. Enumerate in increasing weight."""
    bases = [echelon(hx),echelon(hz)]
    for w in range(1,cap+1):
        for support in combinations(range(n),w):
            v = sum(1<<j for j in support)
            for i,checks in enumerate((hx,hz)):
                if not any((v&r).bit_count()%2 for r in checks) and reduce(v,bases[1-i]):
                    return w,True,dict(type="Z" if i==0 else "X",support=list(support))
    return cap+1,False,None


def coset(v,basis):
    # All pivot positions must be eliminated, including those below a free bit.
    for p,r in sorted(basis.items(),reverse=True):
        if v>>p&1:
            v^=r
    return v


def distance_mitm(hx,hz,n,cap=8):
    """Exact minimum-weight logical search by syndrome collision of two halves.

    Enumerate each subset of weight at most ceil(cap/2). Within a syndrome
    bucket, retain at most two representatives with distinct stabilizer cosets.
    A pair in distinct cosets has nontrivial logical XOR. Overlap can only
    reduce its weight, so increasing total weight yields the exact distance.
    """
    lookup=[]
    for checks,stabilizers in ((hx,hz),(hz,hx)):
        basis=echelon(stabilizers)
        cols=[sum(((r>>j)&1)<<i for i,r in enumerate(checks)) for j in range(n)]
        pivot_cols=[coset(1<<j,basis) for j in range(n)]
        layers=[]
        for w in range((cap+1)//2+1):
            buckets={}
            for support in combinations(range(n),w):
                v=s=t=0
                for j in support:
                    v^=1<<j
                    s^=cols[j]
                    t^=pivot_cols[j]
                bucket=buckets.setdefault(s,[])
                if len(bucket)<2 and all(r[0]!=t for r in bucket):
                    bucket.append((t,v))
            layers.append(buckets)
        lookup.append(layers)
    for w in range(1,cap+1):
        for kind,layers in zip("ZX",lookup):
            a,b=layers[w//2],layers[(w+1)//2]
            for syndrome,values in a.items():
                for p,u in values:
                    for q,v in b.get(syndrome,()):
                        if p!=q:
                            witness=u^v
                            require(witness.bit_count()==w,"minimum-weight ordering")
                            return w,True,dict(type=kind,support=[j for j in range(n) if witness>>j&1])
    return cap+1,False,None

def geometry(l,m,a,b,cap=5):
    hx,hz = matrix(l,m,a,b)
    n = 2*l*m
    require(not any((x&z).bit_count()%2 for x in hx for z in hz),"commutation")
    k = n-len(echelon(hx))-len(echelon(hz))
    if not k or not connected(hx+hz,n):
        return None
    d,exact,witness = distance_mitm(hx,hz,n,cap)
    return dict(l=l,m=m,a=list(a),b=list(b),n=n,k=k,d=d,exact=exact,witness=witness,
                score=str(Fraction(k*d*d,n)))


def scan(l,m,weights,cap=5):
    """Complete finite orbit coverage, with an explicit unfiltered denominator."""
    start = process_time_ns()
    polys = [list(combinations(range(l*m),w)) for w in weights]
    canonical = [sorted({canon(x,l,m) for x in p}) for p in polys]
    if weights[0]==weights[1]:
        raw_count = len(polys[0])**2
        pairs = combinations_with_replacement(canonical[0])
    else:
        raw_count = len(polys[0])*len(polys[1])
        pairs = product(*canonical)
    tested = 0
    valid = []
    for a,b in pairs:
        tested += 1
        hit = geometry(l,m,a,b,cap)
        if hit:
            valid.append(hit)
    exact = [r for r in valid if r["exact"]]
    frontier = [r for r in exact if not any(
        o["k"]>=r["k"] and o["d"]>=r["d"] and (o["k"],o["d"])!=(r["k"],r["d"])
        for o in exact)]
    representatives = {}
    for r in frontier:
        representatives.setdefault((r["k"],r["d"]),r)
    return dict(l=l,m=m,weights=list(weights),raw_ordered_pairs=raw_count,
                orbit_pairs=tested,connected_nonzero=len(valid),exact_distance=len(exact),
                unresolved_distance=len(valid)-len(exact),frontier=list(representatives.values()),
                frontier_complete=len(exact)==len(valid),
                cpu_ns=process_time_ns()-start,
                canonical_counts=[len(x) for x in canonical])


def combinations_with_replacement(values):
    for i,a in enumerate(values):
        for b in values[i:]:
            yield a,b


def verify_ibm(rows,source):
    """Use actual IBM public code builder and HiGHS exact-distance implementation."""
    import sys
    from pathlib import Path
    import subprocess
    sys.path.insert(0,str(Path(source).resolve()))
    from evaluation.bb_code import build_bb_code,get_code_params_fast
    from evaluation.distance_milp import compute_distance_milp
    import binar
    import numpy as np
    out=[]
    for group in rows:
        for r in group["frontier"]:
            l,m=r["l"],r["m"]
            start=process_time_ns()
            code=build_bb_code(l,m,[divmod(v,m) for v in r["a"]],[divmod(v,m) for v in r["b"]])
            n,k=get_code_params_fast(code)
            hx,hz=matrix(l,m,r["a"],r["b"])
            def ms_rank(h):
                a=binar.BitMatrix.from_sparse_rows([[j for j in range(n) if x>>j&1] for x in h],len(h),n)
                return int(binar.rank(a))
            require((n,k)==(r["n"],r["k"]) and n-ms_rank(hx)-ms_rank(hz)==k,"rank mismatch")
            d,cert=compute_distance_milp(code,timeout_per_logical=15,total_timeout=60,early_stop=None)
            require(cert["exact"] is True and d==r["d"],f"IBM MILP mismatch or timeout: {r} vs {d} {cert}")
            out.append(dict(code=r,ibm_distance=int(d),ibm_k=int(k),microsoft_rank_match=True,
                            exact_milp=True,cpu_ns=process_time_ns()-start))
    sha=subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
    return dict(source_commit=sha,checks=out)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ibm-source")
    args=p.parse_args()
    # Full 3x4 and 4x4 orbit panels, weight 5 and 6.
    rows=[scan(l,m,w,cap=6) for l,m in ((3,4),(4,4),(3,5),(3,6)) for w in ((2,3),(3,3))]
    report=dict(panels=rows)
    if args.ibm_source:
        report["independent"]=verify_ibm(rows,args.ibm_source)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
