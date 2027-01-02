"""Proof-carrying exact reachable-state compression of supplied circuit operators."""
from field import *
from quantum import Circuit
from realize import Model
from collections import deque

def reduce(v,red):
    v=list(v);coeff=[]
    for pivot,r in red:
        x=v[pivot];coeff.append(x)
        if x:v=[a-x*b for a,b in zip(v,r,strict=True)]
    return tuple(v),tuple(coeff)

def compress(c,cap=64):
    # Store normalized elimination rows themselves as basis vectors, not only
    # actual reachable states. Reachable linear combinations remain reachable span.
    red=[];todo=deque([c.initial()])
    while todo:
        v=todo.popleft();x,_=reduce(v,red)
        p=next((i for i,a in enumerate(x) if a),None)
        if p is None:continue
        if len(red)>=cap:raise ValueError("basis cap; no certificate")
        q=x[p].inv();b=tuple(a*q for a in x);red.append((p,b))
        todo.extend(c.advance(b,a) for a in range(len(c.gates)))
    B=tuple(r for p,r in red)
    def coords(v):
        x,coef=reduce(v,red)
        if any(x):raise AssertionError("not closed")
        return coef
    model=Model(coords(c.initial()),tuple(tuple(coords(c.advance(r,a)) for r in B) for a in range(len(c.gates))),tuple(r[c.final] for r in B))
    return dict(model=model,basis=B,pivots=tuple(p for p,r in red),rank=len(B))

def lift(coeff,B):return tuple(dot(coeff,col) for col in zip(*B))

def verify(c,r):
    try:
        B=r["basis"];p=r["pivots"];m=r["model"];d=len(B);n=1<<c.qubits
        if d<1 or d!=r["rank"] or m.rank!=d or len(p)!=d or len(set(p))!=d or any(not 0<=j<n for j in p):return False
        if any(len(row)!=n for row in B) or any(row[p[i]]!=ONE or any(row[p[j]] for j in range(i)) for i,row in enumerate(B)):return False
        if len(m.matrices)!=len(c.gates) or any(len(M)!=d or any(len(row)!=d for row in M) for M in m.matrices):return False
        if lift(m.initial,B)!=c.initial() or m.final!=tuple(b[c.final] for b in B):return False
        for a,M in enumerate(m.matrices):
            for i,b in enumerate(B):
                if lift(M[i],B)!=c.advance(b,a):return False
        return True
    except (KeyError,AttributeError,TypeError,IndexError,ValueError):return False
