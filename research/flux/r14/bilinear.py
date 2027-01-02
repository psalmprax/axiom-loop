"""Exact carryless multiplication tensor and zero-scratch conjugation.
Terms (A,B,C) are binary linear forms and output vectors.
"""
from functools import lru_cache
from collections import defaultdict
from itertools import product

def bits(x):
    while x:
        b=x&-x;yield b.bit_length()-1;x^=b

def combine(terms):
    out=defaultdict(int)
    for a,b,c in terms:
        if a and b:out[a,b]^=c
    return tuple(sorted((a,b,c) for (a,b),c in out.items() if c))

def xor_map(mask,images):
    ans=0
    for i in bits(mask):
        if i<len(images):ans^=images[i]
    return ans

@lru_cache(maxsize=None)
def decompose(n,mode):
    if n<1:raise ValueError("width")
    if n==1:return ((1,1,1),)
    if mode=="school":return tuple((1<<i,1<<j,1<<(i+j)) for i in range(n) for j in range(n))
    if mode not in ("binary","hybrid"):raise ValueError("mode")
    candidates=[]
    for s in ((2,) if mode=="binary" else (2,3)):
        if s>n:continue
        k=(n+s-1)//s
        if k>=n:continue
        blocks=[tuple(1<<(i*k+j) if i*k+j<n else 0 for j in range(k)) for i in range(s)]
        child=decompose(k,mode)
        terms=[]
        for i in range(s):
            # Diagonal product also corrects all pairwise cross terms.
            shift=(1<<(2*i*k))
            for j in range(s):
                if i!=j:shift^=1<<((i+j)*k)
            for a,b,c in child:
                u=xor_map(a,blocks[i]);v=xor_map(b,blocks[i]);o=0
                for j in bits(shift):o^=c<<j
                terms.append((u,v,o&((1<<(2*n-1))-1)))
        for i in range(s):
            for j in range(i+1,s):
                block=tuple(a^b for a,b in zip(blocks[i],blocks[j],strict=True))
                for a,b,c in child:terms.append((xor_map(a,block),xor_map(b,block),(c<<((i+j)*k))&((1<<(2*n-1))-1)))
        terms=combine(terms)
        candidates.append(terms)
    # Choose based on actual rank-one terms; tie by estimated frame cost.
    return min(candidates,key=lambda t:(len(t),sum(a.bit_count()+b.bit_count()+c.bit_count()-3 for a,b,c in t),t))

def reduce_poly(x,mod):
    if mod is None:return x
    n=mod.bit_length()-1
    while x.bit_length()>n:x^=mod<<(x.bit_length()-1-n)
    return x

def tensor(n,mode,mod=None):
    if type(n) is not int or not 1<=n<=64 or mod is not None and (type(mod) is not int or mod.bit_length()!=n+1 or not mod&1):raise ValueError("width/modulus")
    return combine((a,b,reduce_poly(c,mod)) for a,b,c in decompose(n,mode))

def verify_tensor(n,terms,mod=None):
    """Independent coefficient reconstruction; valid for arbitrary bit inputs."""
    outbits=n if mod else 2*n-1
    if len(set((a,b) for a,b,c in terms))!=len(terms):return False
    if any(not (0<a<1<<n and 0<b<1<<n and 0<c<1<<outbits) for a,b,c in terms):return False
    for i,j in product(range(n),repeat=2):
        actual=0
        for a,b,c in terms:
            if a>>i&b>>j&1:actual^=c
        # Independently reduce monomial by long division.
        want=1<<(i+j)
        if mod:
            for k in range(i+j,n-1,-1):
                if want>>k&1:want^=mod<<(k-n)
        if actual!=want:return False
    return True

def frame(n,term,pivots=None):
    a,b,c=term
    if pivots is None:pivots=tuple(next(bits(v)) for v in term)
    p,q,r=pivots
    if not(a>>p&b>>q&c>>r&1):raise ValueError("bad pivot")
    # Input stars are incoming; output star is outgoing.
    F={(i,p) for i in bits(a) if i!=p}
    F|={(n+i,n+q) for i in bits(b) if i!=q}
    F|={(2*n+r,2*n+i) for i in bits(c) if i!=r}
    return frozenset(F),(p,n+q,2*n+r)

def greedy_frames(n,terms):
    """Choose disjoint schedule and pivots maximizing cancellation between frames."""
    # Register subproblems are mutually disjoint. Optimize each pivot
    # independently rather than expanding their Cartesian product.
    options=[]
    for a,b,c in terms:
        options.append((
            tuple((p,frozenset((i,p) for i in bits(a) if i!=p))for p in bits(a)),
            tuple((q,frozenset((n+i,n+q) for i in bits(b) if i!=q))for q in bits(b)),
            tuple((r,frozenset((2*n+r,2*n+i) for i in bits(c) if i!=r))for r in bits(c))))
    left=set(range(len(terms)));prev=(frozenset(),)*3;chosen=[]
    while left:
        def best(i):
            trip=tuple(min((len(o^F),p,F) for p,F in axis) for o,axis in zip(prev,options[i],strict=True))
            return sum(x[0] for x in trip),i,tuple(x[1] for x in trip),tuple(x[2] for x in trip)
        _,i,piv,F=min(best(i) for i in left)
        chosen.append((i,piv));left.remove(i);prev=F
    return tuple(chosen)

def emit(n,terms,schedule):
    if sorted(i for i,_ in schedule)!=list(range(len(terms))):raise ValueError("schedule not a partition")
    gates=[];prev=frozenset()
    for i,piv in schedule:
        F,ccx=frame(n,terms[i],piv)
        gates.extend(("cx",a,b) for a,b in sorted(prev-F))
        gates.extend(("cx",a,b) for a,b in sorted(F-prev))
        gates.append(("ccx",*ccx));prev=F
    gates.extend(("cx",a,b) for a,b in sorted(prev))
    return tuple(gates)
def plain_schedule(terms):return tuple((i,tuple(next(bits(v)) for v in t)) for i,t in enumerate(terms))

def verify_schedule(n,terms,schedule,gates):
    if sorted(i for i,_ in schedule)!=list(range(len(terms))):return False
    expected=[];previous=set()
    for i,(p,q,r) in schedule:
        a,b,c=terms[i]
        if min(p,q,r)<0 or not ((a>>p)&(b>>q)&(c>>r)&1):return False
        current=set()
        for j in range(n):
            if a>>j&1 and j!=p:current.add((j,p))
            if b>>j&1 and j!=q:current.add((n+j,n+q))
        for j in range(c.bit_length()):
            if c>>j&1 and j!=r:current.add((2*n+r,2*n+j))
        for x,y in sorted(previous-current):expected.append(("cx",x,y))
        for x,y in sorted(current-previous):expected.append(("cx",x,y))
        expected.append(("ccx",p,n+q,2*n+r));previous=current
    for x,y in sorted(previous):expected.append(("cx",x,y))
    return tuple(expected)==gates

def simulate(gates,state):
    for g,*q in gates:
        if g=="cx":
            if state>>q[0]&1:state^=1<<q[1]
        elif g=="ccx":
            if state>>q[0]&state>>q[1]&1:state^=1<<q[2]
        else:raise ValueError("gate")
    return state

def cost(gates):return sum(g[0]=="ccx" for g in gates),sum(g[0]=="cx" for g in gates)

def depth(gates,width):
    layer=[0]*width
    for _,*q in gates:
        d=1+max(layer[i] for i in q)
        for i in q:layer[i]=d
    return max(layer,default=0)
