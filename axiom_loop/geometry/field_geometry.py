"""AXIOM-GEO R2: recover hidden extension-field geometry from an unlabeled
binary multiplication tensor, then discover a recursively interpolated
bilinear chart. All certificates are exact on the complete basis grid.

Scope: square F2-bilinear maps, finite field isotopes, degree <=32. A failed
bounded generator search is a refusal, not a proof of absence.
"""
from functools import lru_cache
from itertools import combinations
from random import Random
from math import gcd
from .charts import Basis,combine

def pmul(a,b,p):
    z=0;n=p.bit_length()-1
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a>>n:a^=p
    return z

def fpow(x,k,p):
    z=1
    while k:
        if k&1:z=pmul(z,x,p)
        x=pmul(x,x,p);k>>=1
    return z

def prem(a,b):
    if not b:raise ZeroDivisionError
    while a and a.bit_length()>=b.bit_length():a^=b<<(a.bit_length()-b.bit_length())
    return a
def pgcd(a,b):
    while b:a,b=b,prem(a,b)
    return a
def irreducible(p):
    n=p.bit_length()-1
    if n==1:return p==3
    if n<1 or not p&1:return False
    x=2;y=x
    for i in range(1,n+1):
        y=pmul(y,y,p)
        if i<=n//2 and pgcd(y^x,p)!=1:return False
    return y==x
@lru_cache(None)
def modulus(n):
    if n==1:return 3
    # Stable deterministic sparse search, no externally supplied field label.
    for k in range(1,n):
        p=(1<<n)|(1<<k)|1
        if irreducible(p):return p
    for a,b,c in combinations(range(1,n),3):
        p=(1<<n)|(1<<a)|(1<<b)|(1<<c)|1
        if irreducible(p):return p
    for v in range(1,1<<n,2):
        p=(1<<n)|v
        if irreducible(p):return p
    raise AssertionError("no irreducible polynomial")

def inverse_cols(cols):
    B=Basis(cols);n=len(cols)
    if len(B)!=n:raise ValueError("singular coordinate chart")
    out=[]
    for j in range(n):
        r,m=B.reduce(1<<j)
        if r:raise ValueError("incomplete coordinate chart")
        out.append(m)
    return tuple(out)
def mm(A,B):return tuple(combine(A,b)for b in B)
def flatten(A,n):return sum(x<<(n*j)for j,x in enumerate(A))
def unflatten(v,n):return tuple((v>>(n*j))&((1<<n)-1)for j in range(n))
def rank_square(A):return len(Basis(A))
def kernel(cols):
    b=Basis();out=[]
    for j,x in enumerate(cols):
        r,m=b.reduce(x,1<<j)
        if r:b.add(r,m)
        else:out.append(m)
    for k in out:
        if combine(cols,k):raise AssertionError("kernel")
    return out

def recover_field(table,*,limit=4096,seed=532):
    n=len(table)
    if not 1<=n<=32 or any(len(r)!=n or any(not isinstance(x,int)or x<0 or x>=1<<n for x in r)for r in table):raise ValueError("square tensor")
    if n==1:
        if table!=[[1]] and tuple(map(tuple,table))!=((1,),):return None
        return dict(n=1,modulus=3,left=[1],right=[1],output=[1],generator_mask=1,attempts=1)
    left0=next((i for i,row in enumerate(table)if rank_square(row)==n),None)
    if left0 is None:return None
    inv=inverse_cols(table[left0]);T=[mm(inv,row)for row in table];F=[flatten(t,n)for t in T]
    if len(Basis(F))!=n:return None
    # Commuting normalized operators are necessary for a field isotope.
    for i in range(n):
        for j in range(i):
            if mm(T[i],T[j])!=mm(T[j],T[i]):return None
    I=tuple(1<<j for j in range(n));identity=flatten(I,n)
    rng=Random(seed);masks=[1<<i for i in range(n)]
    masks += [(1<<i)|(1<<j)for i,j in combinations(range(n),2)]
    masks += [rng.randrange(1,1<<n)for _ in range(limit)]
    seen=set();attempts=0
    for mask in masks:
        if mask in seen:continue
        seen.add(mask);attempts+=1
        if attempts>limit:break
        op=unflatten(combine(F,mask),n)
        powers=[];B=Basis();A=I
        for k in range(n+1):
            v=flatten(A,n);r,m=B.reduce(v)
            if not r:
                if k!=n:break
                p=(1<<n)|m
                if not irreducible(p):break
                # Every normalized slice must be represented by this field.
                coords=[B.reduce(f)for f in F]
                if any(r for r,m in coords):break
                # Any nonzero cyclic vector gives an independent Krylov basis.
                R=[M[0]for M in powers]
                if rank_square(R)!=n:break
                Ri=inverse_cols(R);L=[m for r,m in coords];O=[combine(table[left0],x)for x in R]
                cert=dict(n=n,modulus=p,left=L,right=list(Ri),output=O,generator_mask=mask,reference_left=left0,attempts=attempts)
                if verify_field(table,cert):return cert
                break
            B.add(v,1<<k);powers.append(A);A=mm(op,A)
    return None

def verify_field(table,c):
    """Independent complete bilinear grid; multiplication evaluated by
    carryless coefficient convolution and polynomial long division."""
    n=c['n'];p=c['modulus']
    if n!=len(table)or p.bit_length()!=n+1 or not irreducible(p):return False
    if any(len(c[k])!=n or rank_square(c[k])!=n for k in ('left','right','output')):return False
    for i in range(n):
        for j in range(n):
            x,y=c['left'][i],c['right'][j];z=0
            for k in range(n):
                if x>>k&1:z^=y<<k
            z=prem(z,p)
            if combine(c['output'],z)!=table[i][j]:return False
    return True

def subfield_basis(p,d):
    n=p.bit_length()-1
    if n%d:raise ValueError("degree does not divide extension")
    B=kernel([fpow(1<<i,1<<d,p)^(1<<i)for i in range(n)])
    if len(B)!=d:raise AssertionError("Frobenius fixed-space rank")
    return B

@lru_cache(None)
def subfield_embedding(p,base_p):
    """Find a root of the exact base defining polynomial in the unique subfield."""
    n=p.bit_length()-1;d=base_p.bit_length()-1
    if n%d:raise ValueError("no subfield")
    if d==1:return (1,)
    B=subfield_basis(p,d)
    for mask in range(1,1<<d):
        x=combine(B,mask);v=0;z=1
        for j in range(d+1):
            if base_p>>j&1:v^=z
            z=pmul(z,x,p)
        if not v:
            R=tuple(fpow(x,j,p)for j in range(d))
            if len(Basis(R))==d:return R
    raise ValueError("embedding absent")

def field_grid(p):
    n=p.bit_length()-1
    return [[pmul(1<<i,1<<j,p)for j in range(n)]for i in range(n)]
def from_terms(n,terms,out_bits=None):
    if out_bits is None:out_bits=n
    if any(a<=0 or b<=0 or w<=0 or a>>n or b>>n or w>>out_bits for a,b,w in terms):raise ValueError("term range")
    return [[combine([w for a,b,w in terms],sum(1<<k for k,(a,b,w) in enumerate(terms)if a>>i&1 and b>>j&1))for j in range(n)]for i in range(n)]
def verify_terms(table,terms):
    n=len(table)
    return from_terms(n,terms,max(1,max(x.bit_length()for r in table for x in r)))==[list(r)for r in table]

def pull_mask(a,cols):
    return sum(((a&c).bit_count()%2)<<j for j,c in enumerate(cols))

def school_terms(p):
    n=p.bit_length()-1
    # Symmetric polynomial convolution using n diagonal products and
    # n(n-1)/2 products of pair sums (cross coefficient reconstruction).
    diag=[fpow(2 if n>1 else 1,2*i,p)for i in range(n)];terms=[]
    for i,j in combinations(range(n),2):
        w=fpow(2 if n>1 else 1,i+j,p);diag[i]^=w;diag[j]^=w
        terms.append((1<<i|1<<j,1<<i|1<<j,w))
    terms += [(1<<i,1<<i,w)for i,w in enumerate(diag)if w]
    if not verify_terms(field_grid(p),terms):raise AssertionError("school product")
    return terms

def mobius(n):
    s=1;k=2
    while k*k<=n:
        if n%k==0:
            s=-s;n//=k
            if n%k==0:return 0
        k+=1
    return -s if n>1 else s
def places_count(q,e):
    if e==1:return q+1
    return sum(mobius(d)*q**(e//d)for d in range(1,e+1)if e%d==0)//e

@lru_cache(None)
def plans(n):
    """Integer allocation of interpolation places across all proper
    subfield degrees. Cost is a certified constructive bound, not a lower bound."""
    candidates=[(n*(n+1)//2,0,())]
    for d in range(1,n):
        if n%d:continue
        need=2*(n//d)-1;dp={0:(0,())}
        for e in range(1,min(6,(n-1)//d)+1):
            if d*e>=n:continue
            cost=plans(d*e)[0][0];cap=min(places_count(1<<d,e),need//e)
            nd={}
            for k,(v,old)in dp.items():
                for m in range(min(cap,(need-k)//e)+1):
                    q=k+m*e;z=v+m*cost
                    if q not in nd or z<nd[q][0]:nd[q]=(z,old+((e,m),))
            dp=nd
        if need in dp:
            v,arr=dp[need];candidates.append((v,d,tuple((e,m)for e,m in arr if m)))
    return tuple(sorted(candidates,key=lambda x:(x[0],x[1],x[2])))

@lru_cache(None)
def place_roots(d,e,needed):
    """Pick distinct Frobenius orbits of length e in a small extension.
    Each orbit represents a distinct degree-e polynomial over F_(2^d)."""
    if e==1:raise ValueError("rational place is separate")
    p=modulus(d*e);q=1<<d;seen=set();roots=[]
    for x in range(1,1<<(d*e)):
        if x in seen:continue
        orbit=[x];y=fpow(x,q,p)
        while y!=x:
            orbit.append(y);y=fpow(y,q,p)
            if len(orbit)>e:raise AssertionError("bad orbit")
        seen.update(orbit)
        if len(orbit)==e:roots.append(x)
        if len(roots)>=needed:break
    if len(roots)!=needed:raise ValueError("insufficient places")
    return p,tuple(roots)

def interp_terms(p,d,arr,*,rational_points=None):
    n=p.bit_length()-1;r=n//d;pd=modulus(d);embed=subfield_embedding(p,pd);beta=2 if n>1 else 1
    base=[pmul(fpow(beta,j,p),t,p)for j in range(r)for t in embed];BI=inverse_cols(base)
    longbase=[pmul(fpow(beta,j,p),t,p)for j in range(2*r-1)for t in embed]
    places=[]
    for e,m in arr:
        if e==1:
            # Infinity is a legitimate last point (leading coefficient).
            al=list(range(1<<d))
            if m>len(al):al.append(None)
            if rational_points is not None:
                al=list(rational_points)
                if len(al)!=m or len(set(al))!=m or any(x is not None and (not isinstance(x,int)or not 0<=x<1<<d)for x in al):raise ValueError("distinct rational places")
            for x in al[:m]:places.append((pd,d,x,tuple(1<<j for j in range(d))))
        else:
            pe,roots=place_roots(d,e,m);em=subfield_embedding(pe,pd)
            for x in roots:places.append((pe,d*e,x,em))
    eval_full=[]
    for j in range(2*r-1):
        for k in range(d):
            v=0;at=0
            for pe,w,a,em in places:
                y=(em[k] if j==2*r-2 else 0)if a is None else pmul(fpow(a,j,pe),em[k],pe)
                v|=y<<at;at+=w
            eval_full.append(v)
    length=(2*r-1)*d;inv=inverse_cols(eval_full)
    # Evaluation of input degree <r at infinity uses coefficient r-1.
    eval_input=[]
    for i in range(n):
        m=BI[i];v=0;at=0
        for pe,w,a,em in places:
            y=0
            for j in range(r):
                c=combine(em,(m>>(j*d))&((1<<d)-1))
                if a is None:
                    if j==r-1:y=c
                else:y^=pmul(fpow(a,j,pe),c,pe)
            v|=y<<at;at+=w
        eval_input.append(v)
    out=[combine(longbase,x)for x in inv]
    terms=[];at=0
    for pe,w,a,em in places:
        mask=(1<<w)-1;columns=[(v>>at)&mask for v in eval_input]
        for x,y,z in synthesize(pe)['terms']:
            term=(pull_mask(x,columns),pull_mask(y,columns),combine(out,z<<at))
            if all(term):terms.append(term)
        at+=w
    if not verify_terms(field_grid(p),terms):raise AssertionError("interpolation tensor")
    return terms

@lru_cache(None)
def synthesize(p):
    n=p.bit_length()-1
    if not irreducible(p):raise ValueError("not a field modulus")
    options=plans(n)
    # For rank ties choose the resulting physically smaller parity circuit.
    best=None;receipts=[]
    for bound,d,arr in options:
        if best is not None and bound>len(best):break
        ts=school_terms(p)if d==0 else interp_terms(p,d,arr)
        score=(len(ts),sum(a.bit_count()+b.bit_count()+w.bit_count()for a,b,w in ts))
        receipts.append(dict(d=d,places=arr,bound=bound,actual_rank=len(ts),parity_weight=score[1]))
        if best is None or score<bestscore:best=ts;bestscore=score;bestplan=(d,arr)
    return dict(n=n,modulus=p,rank=len(best),plan=bestplan,terms=tuple(best),alternatives=receipts)

def transport_terms(c,terms):
    out=[]
    for a,b,w in terms:
        x=pull_mask(a,c['left']);y=pull_mask(b,c['right']);z=combine(c['output'],w)
        if x and y and z:out.append((x,y,z))
    return out

def discover_tensor(table,limit=4096):
    c=recover_field(table,limit=limit)
    if c is None:return dict(recognized=False,reason="no certified field chart in the bounded search")
    s=synthesize(c['modulus']);terms=transport_terms(c,s['terms'])
    if not verify_terms(table,terms):raise AssertionError("transport certificate")
    return dict(recognized=True,certificate=c,subfields={d:subfield_basis(c['modulus'],d)for d in range(1,c['n']+1)if c['n']%d==0},
        rank=len(terms),terms=terms,plan=s['plan'],alternatives=s['alternatives'],verified_basis_pairs=c['n']**2)
