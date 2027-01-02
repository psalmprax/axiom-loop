"""Exact two-wire local synthesis, compared with conventional rules.
All gates in a candidate compare exact 4x4 matrices; no projective quotient.
"""
from quantum import *
from field import *
from functools import lru_cache

G2=(("H",0),("T",0),("TD",0),("X",0),("Z",0),("S",0),("SD",0),
    ("H",1),("T",1),("TD",1),("X",1),("Z",1),("S",1),("SD",1),("CX",0,1),("CX",1,0),("CZ",0,1))
def cost(w):return (sum(G2[a][0] in ("T","TD") for a in w),sum(len(G2[a])==3 for a in w),len(w))
def key(w):return (*cost(w),w)
def compatible(v,w):return all(a<=b for a,b in zip(cost(v),cost(w))) and cost(v)!=cost(w)
def unit(w):return tuple(Circuit(2,G2,i).state(w) for i in range(4))
def append(U,a):return tuple(Circuit(2,G2).advance(row,a) for row in U)
@lru_cache(maxsize=1)
def catalogue2():
    # Keep Pareto nondominated candidates, not only one lexicographic winner.
    table={identity(4):[()]}
    fr=[((),identity(4))]
    for n in range(1,4):
        nf=[]
        for w,U in fr:
            for a in range(len(G2)):
                v=w+(a,);V=append(U,a);nf.append((v,V))
                old=table.setdefault(V,[])
                if not any(cost(u)==cost(v) or compatible(u,v) for u in old):
                    old[:]=[u for u in old if not compatible(v,u)];old.append(v)
        fr=nf
    return table

def conventional_rules():
    out={}
    for i in (0,7):
        for a,b in ((0,0),(1,2),(2,1),(3,3),(4,4),(5,6),(6,5)):
            out[(i+a,i+b)]=()
        for a,b,c in ((1,1,5),(2,2,6),(5,5,4),(6,6,4)):
            out[(i+a,i+b)]=(i+c,)
        out[(i,i+4,i)]=(i+3,)
        out[(i,i+3,i)]=(i+4,)
    for a in (14,15,16):out[(a,a)]=()
    assert all(unit(w)==unit(v) and compatible(v,w) for w,v in out.items())
    return out

RULES=conventional_rules()
def optimize(w,mode):
    w=tuple(w);rec=[]
    while True:
        candidates=[]
        for i in range(len(w)):
            for n in range(1,min(3,len(w)-i)+1):
                old=w[i:i+n]
                options=[RULES[old]] if old in RULES else []
                if mode=="catalogue":options+=catalogue2().get(unit(old),[])
                for new in options:
                    if compatible(new,old):
                        v=w[:i]+new+w[i+n:];candidates.append((key(v),i,old,new,v))
        if not candidates:break
        _,i,old,new,v=min(candidates);rec.append((i,old,new));w=v
    return w,tuple(rec)
def verify(w,v,trace):
    original=w
    for i,a,b in trace:
        if w[i:i+len(a)]!=a or not compatible(b,a) or unit(a)!=unit(b):return False
        w=w[:i]+b+w[i+len(a):]
    return v==w and unit(original)==unit(v)
