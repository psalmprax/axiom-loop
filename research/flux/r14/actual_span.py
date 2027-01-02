"""Enumerate all rank-one directions in actual archived (not necessarily symmetric) span.
For each nonzero left vector, solve exact GF2 linear constraints for right vector.
"""
from symmetric import eliminate
from bilinear import *
from pathlib import Path
import json
P=Path(__file__).parent
def outer(a,b,n=12):return sum(a<<(n*j) for j in bits(b))
def quotient(v,piv):
    # Full reduction is necessary for canonical quotient representatives.
    for j in sorted(piv,reverse=True):
        if v>>j&1:v^=piv[j][0]
    return v
def main():
    terms=tuple(tuple(x)for x in json.loads((P/'prior-plan.json').read_text())['terms'])
    assert verify_tensor(12,terms,0x1053)
    piv={}
    for i,(a,b,c) in enumerate(terms):
        v,k=eliminate(outer(a,b),piv);assert v;piv[v.bit_length()-1]=v,k^(1<<i)
    existing={(a,b)for a,b,c in terms}
    inside=[];new=[];kernel_hist={}
    for a in range(1,4096):
        Q={};kernel=[]
        for j in range(12):
            q=quotient(outer(a,1<<j),piv)
            v,k=eliminate(q,Q)
            if v:Q[v.bit_length()-1]=v,k^(1<<j)
            else:kernel.append(k^(1<<j))
        kernel_hist[len(kernel)]=kernel_hist.get(len(kernel),0)+1
        members=[0]
        for k in kernel:members += [v^k for v in members]
        for b in members[1:]:
            v,k=eliminate(outer(a,b),piv);assert not v
            inside.append((a,b))
            if (a,b)not in existing:new.append((a,b,k))
    disjoint=all(not(k&q)for i,(_,_,k)in enumerate(new)for _,_,q in new[:i])
    groups=[]
    for a,b,k in new:
        arr=[terms[j]for j in bits(k)]+[(a,b,0)]
        v=0
        for x,y,c in arr:v^=outer(x,y)
        assert v==0
        groups.append(dict(terms=arr,distinct=len({c for x,y,c in arr}),lower=len(arr)-max(sum(c==d for x,y,d in arr)for _,_,c in arr)))
    exact=disjoint and sum(k.bit_count()for _,_,k in new)==len(terms) and len(inside)-len(terms)==len(new)
    return dict(term_count=len(terms),rank=len(piv),left_vectors=4095,right_vectors_implicit=4095*4095,rank_one_in_span=len(inside),kernel_hist=kernel_hist,extra_count=len(new),disjoint_relations=disjoint,relations_cover_source=sum(k.bit_count()for _,_,k in new),minimum_fixed_span_rank=sum(g['lower']for g in groups)if exact else None,groups=groups)
if __name__=="__main__":print(json.dumps(main(),indent=2))
