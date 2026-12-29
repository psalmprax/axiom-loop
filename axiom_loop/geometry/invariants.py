"""Discover invariant bilinear geometries from exact transformation matrices.

Solve A^T G A = G for symmetric and alternating forms over Q or F2.
A basis of the invariant solution space is independently checked. Finding a
full-rank candidate is bounded; a failed witness search is not nonexistence
unless the finite space was exhausted (or the solution space is zero).
"""
from fractions import Fraction
from itertools import product
from random import Random

def val(x,p):return int(x)%2 if p==2 else Fraction(x)
def rank(M,p=None):
    a=[[val(v,p)for v in r]for r in M];k=0
    if not a:return 0
    for j in range(len(a[0])):
        q=next((i for i in range(k,len(a))if a[i][j]),None)
        if q is None:continue
        a[k],a[q]=a[q],a[k];v=a[k][j]
        a[k]=[val(x/v,p)if p is None else x for x in a[k]]
        for i in range(len(a)):
            if i==k:continue
            u=a[i][j]
            if u:a[i]=[val(x-u*y,p)for x,y in zip(a[i],a[k])]
        k+=1
        if k==len(a):break
    return k

def nullspace(A,n,p=None):
    a=[[val(v,p)for v in r]for r in A];k=0;piv=[]
    for j in range(n):
        pos=next((i for i in range(k,len(a))if a[i][j]),None)
        if pos is None:continue
        a[k],a[pos]=a[pos],a[k];v=a[k][j]
        if p is None:a[k]=[x/v for x in a[k]]
        for i in range(len(a)):
            if i==k:continue
            u=a[i][j]
            if u:a[i]=[val(x-u*y,p)for x,y in zip(a[i],a[k])]
        piv.append(j);k+=1
        if k==len(a):break
    out=[]
    for j in range(n):
        if j in piv:continue
        v=[val(0,p)]*n;v[j]=val(1,p)
        for i,q in enumerate(piv):v[q]=val(-a[i][j],p)
        out.append(v)
    return out

def transpose(A):return [list(r)for r in zip(*A)]
def matmul(A,B,p=None):
    return [[val(sum(x*y for x,y in zip(a,b)),p)for b in zip(*B)]for a in A]
def ident(n):return [[int(i==j)for j in range(n)]for i in range(n)]
def invariance(A,G,p=None):
    return matmul(transpose(A),matmul(G,A,p),p)==G
def signature(G):
    """Exact inertia under symmetric rational congruence."""
    A=[[Fraction(x)for x in r]for r in G];plus=minus=zero=0
    while A:
        n=len(A);q=next((i for i in range(n)if A[i][i]),None)
        if q is None:
            pos=next(((i,j)for i in range(n)for j in range(i+1,n)if A[i][j]),None)
            if pos is None:zero+=n;break
            # replace e_i by e_i+e_j; its diagonal is now nonzero
            i,j=pos
            for k in range(n):A[i][k]+=A[j][k]
            for k in range(n):A[k][i]+=A[k][j]
            q=i
        A[0],A[q]=A[q],A[0]
        for r in A:r[0],r[q]=r[q],r[0]
        v=A[0][0]
        if v>0:plus+=1
        else:minus+=1
        A=[[A[i][j]-A[i][0]*A[0][j]/v for j in range(1,n)]for i in range(1,n)]
    return plus,minus,zero

def infer(maps,kind,p=None,max_trials=10000,seed=530):
    if not maps or p not in (None,2)or kind not in ("symmetric","alternating"):raise ValueError("domain")
    n=len(maps[0])
    if n<1 or n>12 or max_trials<1:raise ValueError("bounds")
    A=[[[val(v,p)for v in r]for r in m]for m in maps]
    if any(len(m)!=n or any(len(r)!=n for r in m)for m in A):raise ValueError("matrix shape")
    # Parameter basis of all forms with specified symmetry.
    forms=[]
    for i in range(n):
        for j in range(i if kind=="symmetric" else i+1,n):
            G=[[val(0,p)for _ in range(n)]for _ in range(n)]
            G[i][j]=val(1,p)
            G[j][i]=val(-1 if kind=="alternating" else 1,p);forms.append(G)
    # Each transformed basis matrix contributes a column in the homogeneous system.
    equations=[]
    for m in A:
        diffs=[]
        for G in forms:
            H=matmul(transpose(m),matmul(G,m,p),p)
            diffs.append([val(H[i][j]-G[i][j],p)for i in range(n)for j in range(n)])
        equations.extend(list(map(list,zip(*diffs))))
    coeff=nullspace(equations,len(forms),p)
    def build(c,fs=forms):
        return [[val(sum(a*g[i][j]for a,g in zip(c,fs)),p)for j in range(n)]for i in range(n)]
    solution=[build(c)for c in coeff]
    for G in solution:
        if not all(invariance(m,G,p)for m in A):raise AssertionError("independent invariant check")
    d=len(solution);best=None;best_rank=0;tried=0;exhausted=False
    def candidates():
        for j in range(d):yield tuple(int(i==j)for i in range(d))
        if p==2 and (1<<d)<=max_trials:
            for m in range(1,1<<d):yield tuple((m>>i)&1 for i in range(d))
        else:
            r=Random(seed)
            for _ in range(max_trials):yield tuple(r.randrange(2)if p==2 else r.randrange(-2,3)for _ in range(d))
    seen=set()
    if d:
        for c in candidates():
            if c in seen or not any(c):continue
            if tried>=max_trials:break
            seen.add(c);tried+=1;G=build(c,solution);r=rank(G,p)
            if r>best_rank:best=G;best_rank=r
            if r==n:break
    exhausted=(d==0 or (p==2 and tried==(1<<d)-1))
    if best is not None and not all(invariance(m,best,p)for m in A):raise AssertionError("witness")
    return dict(kind=kind,field="GF2"if p==2 else "Q",dimension=n,invariant_space_dimension=d,
        basis=solution,witness=best,witness_rank=best_rank,nondegenerate=best_rank==n,
        trial_count=tried,exhausted=exhausted,signature=signature(best)if p is None and kind=="symmetric"and best else None)
