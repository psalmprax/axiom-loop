"""Small exact all-input phase-preserving Clifford+T peephole compiler.
The only accepted relation is matrix equality, not probability/projective equality.
"""
from quantum import *
from field import *
from itertools import product
from functools import lru_cache

NAMES=("H","T","TD","X","Z","S","SD")
GATES=tuple((a,0) for a in NAMES)
def expense(w):return (sum(a in (1,2) for a in w),len(w))
def key(w):return (*expense(w),w)
def unit(w):
    # Stored as rows of input-basis outputs, i.e. transpose of usual convention.
    return tuple(Circuit(1,GATES,i).state(w) for i in range(2))
def append(U,a):
    c=Circuit(1,GATES)
    return tuple(c.advance(row,a) for row in U)
@lru_cache(maxsize=1)
def catalogue():
    table={identity(2):()}
    frontier=[((),identity(2))]
    for n in range(1,5):
        nf=[]
        for w,U in frontier:
            for a in range(len(NAMES)):
                v=w+(a,);V=append(U,a);nf.append((v,V))
                if V not in table or key(v)<key(table[V]):table[V]=v
        frontier=nf
    return table

def optimize(w):
    w=tuple(w);ret=[]
    while True:
        best=None
        for i in range(len(w)):
            for n in range(1,min(4,len(w)-i)+1):
                old=w[i:i+n];new=catalogue().get(unit(old))
                if new is not None and expense(new)<expense(old):
                    v=w[:i]+new+w[i+n:]
                    candidate=(key(v),i,old,new,v)
                    if best is None or candidate<best:best=candidate
        if best is None:break
        _,i,old,new,v=best;ret.append((i,old,new));w=v
    return w,tuple(ret)
def verify_rewrites(original,optimized,records):
    w=tuple(original)
    for i,old,new in records:
        if w[i:i+len(old)]!=old or expense(new)>=expense(old) or unit(old)!=unit(new):return False
        w=w[:i]+new+w[i+len(old):]
    return w==optimized and unit(original)==unit(optimized)
