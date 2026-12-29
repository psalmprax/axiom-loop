"""Finite exact-geometry neighbourhoods for monotone circuit re-entry.

A fixed point is relative to the explicitly defined move families, not a
claim that the underlying Boolean map has globally minimum gate complexity.
"""
from functools import lru_cache
from collections import defaultdict
from .frame_reentry import commute,prune_pairs,_apply_rows,transpose,linear_reduce,ordered_schedule
from .bilinear_native import bits

def block_reduce(A,block=3,*,sparse=False):
    """Four-Russians-style duplicate block pattern elimination, then exact
    free-row pivoting, deferring the final physical permutation."""
    n=len(A);B=list(A);free=set(range(n));remaining=set(range(n));g=[]
    while remaining:
        cols=sorted(remaining,key=lambda c:(sum(v>>c&1 for v in B),c)if sparse else(c,))[:block]
        mask=sum(1<<j for j in cols);seen={}
        for i in sorted(free):
            v=B[i]&mask
            if not v:continue
            if v in seen:
                j=seen[v];B[i]^=B[j];g.append((33,j,i))
            else:seen[v]=i
        for c in cols:
            ids=[j for j,v in enumerate(B)if v>>c&1]
            pivots=[j for j in ids if j in free]
            if not pivots:raise ValueError("singular matrix")
            def score(i):return sum((B[j]^B[i]).bit_count()-B[j].bit_count()for j in ids if j!=i)+B[i].bit_count()
            p=min(pivots,key=score)
            for j in ids:
                if j!=p:B[j]^=B[p];g.append((33,p,j))
            free.remove(p);remaining.remove(c)
    for i in range(n):
        if B[i]!=1<<i:
            j=B.index(1<<i);B[i],B[j]=B[j],B[i];g.append((34,i,j))
    if _apply_rows(A,g)!=[1<<i for i in range(n)]:raise AssertionError("block elimination")
    return g

@lru_cache(maxsize=8192)
def linear_portfolio(A):
    ident=[1<<i for i in range(len(A))]
    best=linear_reduce(A,seed=537,variants=4)
    for block in (2,3,4,5):
        for sparse in (False,True):
            for flip in (False,True):
                g=block_reduce(transpose(A)if flip else A,block,sparse=sparse)
                if flip:g=[(op,b,a)for op,a,b in reversed(g)]
                if _apply_rows(A,g)!=ident:raise AssertionError("transpose block reduction")
                if len(g)<len(best):best=g
    return tuple(reversed(best)) # implement A, rather than reduce A

def optimize_runs(ops,w=24):
    out=[];run=[]
    def flush():
        for lane in range(3):
            loc=[(op,a%w,b%w)for op,a,b in run if a//w==lane]
            if any(a//w!=b//w for op,a,b in run):raise ValueError("cross-tile affine map")
            if len(loc)>=10:
                A=tuple(_apply_rows([1<<j for j in range(w)],loc));c=linear_portfolio(A)
                if _apply_rows([1<<j for j in range(w)],c)!=list(A):raise AssertionError("linear portfolio")
                if len(c)<len(loc):loc=c
            out.extend((op,a+lane*w,b+lane*w)for op,a,b in loc)
        run.clear()
    for g in ops:
        if g[0]==49:flush();out.append(g)
        elif g[0]in(33,34):run.append(g)
        else:raise ValueError("unsupported operation")
    flush()
    return out

def commute_sweep(ops,reverse=False):
    """Move individual affine gates past a nonlinear stamp only when they
    commute with the stamp and every gate retained to its right. Reversing
    a self-inverse native circuit implements the opposite sweep."""
    if reverse:return list(reversed(commute_sweep(list(reversed(ops)))))
    out=[];run=[]
    for stamp in ops:
        if stamp[0]!=49:run.append(stamp);continue
        stay=[];move=[]
        for g in reversed(run):
            if commute(g,stamp)and all(commute(g,h)for h in stay):move.append(g)
            else:stay.append(g)
        out.extend(reversed(stay));out.append(stamp);run=list(reversed(move))
    out+=run
    return out

def tile_cost(ops,images,w=24):
    """Exact expanded R52 native count and CX-equivalent count, without
    materializing the full rectangle for every candidate. Derivative columns
    come from the rightmost output lane, whose chart is identical across lanes."""
    mask=(1<<w)-1;v=[i>>(2*w)for i in images]
    if any((i&((1<<(2*w))-1))or i>>(3*w)for i in images):raise ValueError("non-local derivative column")
    best=[i.bit_count()for i in v];cost=cl=0
    for op,*q in ops:
        if op==49:cost+=6;continue
        if op not in(33,34):raise ValueError("non-affine")
        j=q[0]//w;mult=(2,6,3)[j];cost+=mult;cl+=mult*(3 if op==34 else 1)
        if j==2:
            a,b=(x%w for x in q)
            for k,x in enumerate(v):
                if op==33:
                    if x>>a&1:x^=1<<b
                elif (x>>a^x>>b)&1:x^=(1<<a)|(1<<b)
                v[k]=x;best[k]=min(best[k],x.bit_count())
    assert v==[i>>(2*w)for i in images]
    f=sum(best);return cost+f,cl+f

def feasible_pivots(terms,order,prefs,w=24):
    """Reconstruct exact masks in the replay trajectory; enumerate all
    feasible single-coordinate pivots in that trajectory."""
    rows=[list(t)for t in terms];masks={}
    for pos,i in enumerate(order):
        masks[i]=tuple(rows[i])
        for j in range(3):
            p=prefs[i][j];mask=rows[i][j]
            if not mask>>p&1:raise ValueError("invalid replay pivot")
            other=mask^(1<<p)
            for z in order[pos+1:]:
                if rows[z][j]>>p&1:rows[z][j]^=other
    return masks

def sweep_paths(single):
    """Bounded two- and three-sweep lookahead. Intermediate circuits may tie
    or grow; none is admitted until the complete path has been evaluated.
    Share the common prefix computations instead of reenacting them."""
    cached={():single}
    for path in ((False,), (True,), (False,False),(False,True),(True,False),(True,True),(False,True,False),(True,False,True)):
        x=commute_sweep(cached[path[:-1]],path[-1])
        x=prune_pairs(optimize_runs(prune_pairs(x)[0]))[0]
        cached[path]=x
        if len(path)>1:yield ''.join('L'if b else'R'for b in path),x
