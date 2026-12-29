"""Finite affine-chart normal forms for signed reversible permutations.

Cost counts CCX/CCZ, not the Clifford coordinate changes. Candidate families
are one/two quadratic transvections and one/two decomposable cubic phase
forms. Every emitted normal form is verified on every chart basis state.
"""
from functools import lru_cache
from itertools import combinations,product,permutations
from .charts import Basis,combine

def anf(n,t):
    for j in range(n):
        for i in range(1<<n):
            if i>>j&1 and t>>(i^(1<<j))&1:t^=1<<i
    return t

def degree(t):
    return max((i.bit_count()for i in range(t.bit_length())if t>>i&1),default=0)

def fval(mask,x):return (mask&x).bit_count()%2
def truthfun(n,f):return sum(int(bool(f(x)))<<x for x in range(1<<n))
def polyval(poly,x):return sum(1 for i in range(poly.bit_length())if poly>>i&1 and i&x==i)%2
def part(poly,k):return sum(1<<i for i in range(poly.bit_length())if poly>>i&1 and i.bit_count()==k)
def affine(n,p):
    c=p[0];cols=[p[1<<i]^c for i in range(n)]
    if len(set(p))!=(1<<n):return None
    if all(p[x]==c^combine(cols,x)for x in range(1<<n)):return (c,tuple(cols))
    return None

@lru_cache(None)
def forms(n,k):
    """One exact decomposable homogeneous degree-k form per projective basis."""
    vals={}
    for masks in combinations(range(1,1<<n),k):
        if len(Basis(masks))!=k:continue
        # Coefficients of highest degree via determinants over F2.
        if k==2:
            a,b=masks
            q=sum(1<<(1<<i|1<<j)for i,j in combinations(range(n),2)if
                (((a>>i)&1)*((b>>j)&1))^(((a>>j)&1)*((b>>i)&1)))
        else:
            q=0
            for ids in combinations(range(n),k):
                d=0
                for p in permutations(ids):
                    d^=int(all(m>>i&1 for m,i in zip(masks,p)))
                if d:q|=1<<sum(1<<i for i in ids)
        if q:vals.setdefault(q,masks)
    return vals

def evaluate(n,candidate,x):
    sign=polyval(candidate["phase_clifford_anf"],x)
    for masks in candidate["phase_products"]:sign^=int(all(fval(a,x)for a in masks))
    y=x
    for a,b,ca,cb,v in candidate["translations"]:
        if (fval(a,y)^ca) and (fval(b,y)^cb):y^=v
    c,cols=candidate["affine"]
    return c^combine(cols,y),sign

def phase_form(n,phase,limit):
    p=anf(n,phase)
    if degree(p)>3:return None
    high=part(p,3);choices=[]
    if not high:choices=[()]
    elif limit>=1 and high in forms(n,3):choices=[(forms(n,3)[high],)]
    elif limit>=2:
        f=forms(n,3)
        choices=[(v,f[high^q]) for q,v in f.items()if high^q in f]
    if not choices and limit>=3:
        f=forms(n,3)
        for a,b in combinations(f,2):
            c=high^a^b
            if c in f and c!=a and c!=b:choices=[(f[a],f[b],f[c])];break
    if not choices:return None
    masks=choices[0];res=p
    for a in masks:res^=anf(n,truthfun(n,lambda x:all(fval(t,x)for t in a)))
    if degree(res)>2:raise AssertionError("phase decomposition")
    return masks,res

def permutation_form(n,p,limit):
    Q=[anf(n,truthfun(n,lambda x,j=j:p[x]>>j&1))for j in range(n)]
    if any(degree(q)>2 for q in Q):return None
    high=[part(q,2)for q in Q];B=Basis(high);r=len(B)
    if not r:
        a=affine(n,p)
        return ((),a) if a is not None else None
    if r>limit or r>3:return None
    f=forms(n,2);directions=[]
    basis=tuple(q for q,m in B.rows.values())
    inside=[combine(basis,m)for m in range(1,1<<r)if combine(basis,m)in f]
    def push(qs):
        R=Basis(qs)
        if len(R)!=len(qs):return
        w=[0]*len(qs)
        for j,h in enumerate(high):
            z,m=R.reduce(h)
            if z:return
            for i in range(len(qs)):
                if m>>i&1:w[i]|=1<<j
        if all(w):directions.append(tuple((f[q],v)for q,v in zip(qs,w)))
    # Exact coordinate-span bases inside the target.
    for qs in combinations(inside,r):push(qs)
    if r==1 and limit>=2:
        q=basis[0]
        for a in f:
            if a<q^a and q^a in f:push((a,q^a))
    if limit>=3:
        if r==2:
            classes={}
            for q in f:
                k=B.reduce(q)[0]
                if k:classes.setdefault(k,[]).append(q)
            for q in classes.values():
                for qs in combinations(inside+q,3):push(qs)
        elif r==1:
            q=basis[0]
            for a,b in combinations(f,2):
                c=q^a^b
                if b<c and c in f:push((a,b,c))
    # Cap only the speculative three-coordinate family; every accepted
    # result still undergoes complete value and phase re-evaluation.
    directions.sort(key=lambda q:(len(q),q));directions=directions[:8192]
    for dirs in directions:
        for cs in product(range(4),repeat=len(dirs)):
            pairs=[(ab[0],ab[1],t&1,t>>1,w)for (ab,w),t in zip(dirs,cs)]
            residual=[]
            for x in range(1<<n):
                y=p[x]
                for a,b,c,d,w in pairs:
                    if (fval(a,x)^c) and (fval(b,x)^d):y^=w
                residual.append(y)
            af=affine(n,residual)
            if af is None:continue
            inv={y:x for x,y in enumerate(residual)}
            seq=[(a,b,c,d,inv[af[0]^w])for a,b,c,d,w in pairs]
            if any(not v or fval(a,v)or fval(b,v)for a,b,c,d,v in seq):continue
            for order in permutations(seq):
                ok=True
                for x in range(1<<n):
                    y=x
                    for a,b,c,d,v in order:
                        if (fval(a,y)^c) and(fval(b,y)^d):y^=v
                    if residual[y]!=p[x]:ok=False;break
                if ok:return order,af
    return None

def normal_form(n,p,phase,old_cost):
    if n<1 or n>6 or sorted(p)!=list(range(1<<n)):raise ValueError("signed permutation")
    if phase<0 or phase.bit_length()>1<<n:raise ValueError("phase")
    for newcost in range(min(old_cost,4)):
        for pcost in range(newcost+1):
            ph=phase_form(n,phase,pcost)
            if ph is None:continue
            t=permutation_form(n,p,newcost-len(ph[0]))
            if t is None:continue
            c=dict(phase_products=ph[0],phase_clifford_anf=ph[1],translations=t[0],affine=t[1])
            count=len(c["phase_products"])+len(c["translations"])
            if count>=old_cost:continue
            if any(evaluate(n,c,x)!=(p[x],(phase>>x)&1)for x in range(1<<n)):raise AssertionError("normal form verification")
            return dict(cost=count,normal=c)
    return None
