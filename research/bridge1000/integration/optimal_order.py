"""Exact bounded elimination ordering for the six typed factor domains.

Scope multiset after eliminating S is determined by S, independent of order:
untouched original factors, and one boundary factor per connected component
of the eliminated-variable incidence graph (including isolated variables).
"""
from itertools import product, permutations
from math import prod
from functools import lru_cache
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from representation_bridge import parse,certify,verify,optimize

def optimal_order(spec,limit=12):
    g=parse(spec);elim=tuple(v for v in g.dims if v not in g.keep);n=len(elim)
    if n>limit:raise ValueError('exact subset search limit exceeded')
    original=tuple(frozenset(f.scope)for f in g.factors)
    @lru_cache(None)
    def scopes(mask):
        S={v for i,v in enumerate(elim)if mask>>i&1}
        parent={v:v for v in S}
        def find(v):
            while parent[v]!=v:
                parent[v]=parent[parent[v]];v=parent[v]
            return v
        def union(a,b):
            a,b=find(a),find(b)
            if a!=b:parent[b]=a
        for f in original:
            t=sorted(f&S)
            for x in t[1:]:union(t[0],x)
        groups={find(v):set()for v in S};out=[]
        for f in original:
            x=sorted(f&S)
            if x:groups[find(x[0])].update(f-S)
            else:out.append(f)
        return tuple(out+[frozenset(x)for x in groups.values()])
    @lru_cache(None)
    def search(mask):
        fs=scopes(mask)
        if mask==(1<<n)-1:return prod(g.dims[x]for x in g.keep)*(len(fs)+1),()
        best=None
        for i,v in enumerate(elim):
            if mask>>i&1:continue
            touched=[f for f in fs if v in f];union=set().union(*touched)|{v}
            cost=prod(g.dims[x]for x in union)*(len(touched)+1)
            tail,ordrest=search(mask|(1<<i))
            candidate=(cost+tail,(v,)+ordrest)
            if best is None or candidate<best:best=candidate
        return best
    predicted,order=search(0);c=certify(spec,order)
    assert verify(spec,c) and sum(c['operations'].values())==predicted
    before=optimize(spec);baseline_cost=sum(before['certificate']['operations'].values())
    assert c['output']==before['certificate']['output'] and predicted<=baseline_cost
    return {'certificate':c,'optimal_order':list(order),'exact_operation_count':predicted,
            'prior_portfolio_operations':baseline_cost,'saved_vs_portfolio':baseline_cost-predicted,
            'subset_states':search.cache_info().currsize,'scope':'globally minimum for the exact engine logical operation count and fixed factor graph, not wall-clock or alternate representations'}
