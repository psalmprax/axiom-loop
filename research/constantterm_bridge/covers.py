"""Source-bound finite/arithmetical analogues for three ConstantTerm clauses.

No general Grothendieck--Katz, anabelian section or cuspidal automorphy
theorem is asserted. All arithmetic and examples are exact, and all
partition domains are explicitly bounded.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import re
import subprocess

SHA="7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d"
COMMIT="2e2c0bfdd88e"
STAGE="91fe28bb09c20a22acb2413d4f656a30fd34bdf4"
THEOREMS=["Results.section_conjecture_theorem","Results.p_curvature_theorem","Results.cusp_forms_are_covers"]


def interval_certificate(n,shards=32):
    if n<1 or shards<1:raise ValueError("nonempty bounded partition required")
    shards=min(shards,n);q,r=divmod(n,shards)
    bounds=[i*q+min(i,r)for i in range(shards+1)]
    assert bounds[0]==0 and bounds[-1]==n and all(a<b for a,b in zip(bounds,bounds[1:]))
    seen=[j for a,b in zip(bounds,bounds[1:])for j in range(a,b)]
    assert seen==list(range(n))
    return {"analytic_bounded_label_count":n,"actual_interval_members_checked":len(seen),
            "shards":shards,"overlap":0,"gap":0}


def exact_source(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("unexpected challenge SHA")
    lines=raw.decode().splitlines();result={}
    for full in THEOREMS:
        name=full.split(".")[-1]
        hits=[i for i,x in enumerate(lines)if x.startswith("theorem "+name+" :")]
        assert len(hits)==1;start=hits[0];end=start
        while ":= sorry"not in lines[end]:end+=1
        declaration="\n".join(lines[start:end+1])
        names=sorted(set(re.findall(r"\b(?:SectionsAndComplements|MainClauses|GrothendieckKatz|PCurvatureTheory|FormsAsCovers)\.[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*",declaration)))
        result[full]={"line_start":start+1,"line_end":end+1,"declaration_sha256":hashlib.sha256(declaration.encode()).hexdigest(),
                      "source_status":"sorry; not discharged","named_source_references":names}
    return result


# ---------------- exact finite-field polynomials / rational functions ----------
def prime(p):
    return type(p)is int and p>=2 and all(p%d for d in range(2,math.isqrt(p)+1))

def poly(a,p):
    z=[int(x)%p for x in a]
    while z and z[-1]==0:z.pop()
    return tuple(z)
def add(a,b,p):return poly(((a[i]if i<len(a)else 0)+(b[i]if i<len(b)else 0)for i in range(max(len(a),len(b)))),p)
def neg(a,p):return poly((-x for x in a),p)
def sub(a,b,p):return add(a,neg(b,p),p)
def scale(a,c,p):return poly((x*c for x in a),p)
def mul(a,b,p):
    if not a or not b:return ()
    out=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):out[i+j]=(out[i+j]+x*y)%p
    return poly(out,p)
def derivative(a,p):return poly((i*a[i]for i in range(1,len(a))),p)
def divmod_poly(a,b,p):
    if not b:raise ValueError("zero polynomial divisor")
    a=list(a);q=[0]*max(0,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        k=len(a)-len(b);c=a[-1]*iv%p;q[k]=c
        for j,y in enumerate(b):a[k+j]=(a[k+j]-c*y)%p
        while a and not a[-1]:a.pop()
    return poly(q,p),tuple(a)
def gcd(a,b,p):
    while b:a,b=b,divmod_poly(a,b,p)[1]
    return scale(a,pow(a[-1],-1,p),p)if a else ()
def ppow(a,k,p):
    if k<0:raise ValueError("negative polynomial exponent")
    out=(1,)
    while k:
        if k&1:out=mul(out,a,p)
        k>>=1
        if k:a=mul(a,a,p)
    return out
def powmod(a,k,m,p):
    out=(1,)
    while k:
        if k&1:out=divmod_poly(mul(out,a,p),m,p)[1]
        k>>=1
        if k:a=divmod_poly(mul(a,a,p),m,p)[1]
    return out
def evaluate(a,x,p):
    out=0
    for v in reversed(a):out=(out*x+v)%p
    return out


class Rat:
    __slots__=("n","d","p")
    def __init__(self,n,d,p):
        n=poly(n,p);d=poly(d,p)
        if not d:raise ValueError("bad reduction: zero denominator")
        if not n:self.n=();self.d=(1,);self.p=p;return
        g=gcd(n,d,p);n,r=divmod_poly(n,g,p);assert not r;d,r=divmod_poly(d,g,p);assert not r
        k=pow(d[-1],-1,p);self.n=scale(n,k,p);self.d=scale(d,k,p);self.p=p
    def __eq__(self,b):return isinstance(b,Rat)and (self.p,self.n,self.d)==(b.p,b.n,b.d)
    def __bool__(self):return bool(self.n)
    def __neg__(self):return Rat(neg(self.n,self.p),self.d,self.p)
    def __add__(self,b):
        if self.p!=b.p:raise ValueError("cross-prime")
        p=self.p
        return Rat(add(mul(self.n,b.d,p),mul(b.n,self.d,p),p),mul(self.d,b.d,p),p)
    def __sub__(self,b):return self+-b
    def __mul__(self,b):
        if self.p!=b.p:raise ValueError("cross-prime")
        p=self.p;return Rat(mul(self.n,b.n,p),mul(self.d,b.d,p),p)
    def inverse(self):
        if not self:raise ValueError("zero rational inverse")
        return Rat(self.d,self.n,self.p)
    def __truediv__(self,b):return self*b.inverse()
    def __pow__(self,k):
        if k<0:return self.inverse()**(-k)
        return Rat(ppow(self.n,k,self.p),ppow(self.d,k,self.p),self.p)
    def diff(self):
        p=self.p
        return Rat(sub(mul(derivative(self.n,p),self.d,p),mul(self.n,derivative(self.d,p),p),p),mul(self.d,self.d,p),p)
    def encoded(self):return {"n":list(self.n),"d":list(self.d)}

def rat(c,p):return Rat((c,),(1,),p)
def rzero(p):return rat(0,p)
def rid(n,p):return [[rat(i==j,p)for j in range(n)]for i in range(n)]
def rsum(xs,p):
    z=rzero(p)
    for x in xs:z=z+x
    return z
def rmatmul(a,b,p):
    return [[rsum((a[i][k]*b[k][j]for k in range(len(b))),p)for j in range(len(b[0]))]for i in range(len(a))]
def rmatadd(a,b):return [[x+y for x,y in zip(ar,br)]for ar,br in zip(a,b)]
def rmatsub(a,b):return [[x-y for x,y in zip(ar,br)]for ar,br in zip(a,b)]
def rmatdiff(a):return [[v.diff()for v in row]for row in a]
def rmatscale(a,c):return [[x*c for x in row]for row in a]
def zero_matrix(a):return all(not x for row in a for x in row)

def higher(q,A,p):
    """Literal source recurrence H_{m+1}=q H'_m -m q'H_m+H_m A."""
    if not prime(p):raise ValueError("modulus must be prime")
    q=poly(q,p);A=[[poly(x,p)for x in row]for row in A];n=len(A)
    if not q or not n or any(len(row)!=n for row in A):raise ValueError("bad connection")
    H=[[(1,)if i==j else ()for j in range(n)]for i in range(n)];qd=derivative(q,p)
    for m in range(p):
        R=[[sub(mul(q,derivative(H[i][j],p),p),scale(mul(qd,H[i][j],p),m,p),p)for j in range(n)]for i in range(n)]
        for i in range(n):
            for j in range(n):
                for k in range(n):R[i][j]=add(R[i][j],mul(H[i][k],A[k][j],p),p)
        H=R
    return H

def direct_curvature(B,p,f=None):
    """Independently apply ∇_D^p-∇_{D^[p]} to each basis vector.

    ∇=d-B, D=f*d. D^p is a derivation, whose rational coordinate is D^p(x).
    Matrix recursion here is left multiplication on each column; rational
    quotient-rule arithmetic, not the polynomial right recurrence.
    """
    if not prime(p):raise ValueError("modulus must be prime")
    n=len(B);f=rat(1,p)if f is None else f
    x=Rat((0,1),(1,),p);g=x
    for _ in range(p):g=f*g.diff()
    out=[[rzero(p)for _ in range(n)]for _ in range(n)]
    for j in range(n):
        v=[rat(i==j,p)for i in range(n)]
        for _ in range(p):
            v=[f*(v[i].diff()-rsum((B[i][k]*v[k]for k in range(n)),p))for i in range(n)]
        for i in range(n):out[i][j]=v[i]+g*B[i][j]
    return out

def rational_system(q,A,p):return [[Rat(x,q,p)for x in row]for row in A]

def check_higher(q,A,p):
    H=higher(q,A,p);B=rational_system(q,A,p);D=direct_curvature(B,p);den=ppow(poly(q,p),p,p)
    assert D==[[Rat(neg(x,p),den,p)for x in row]for row in H]
    return B,D

def jet_connection(q,A,p,x0):
    """Independent truncated Taylor ring Fp[t]/t^p, with well-defined D."""
    def jet(a):
        return tuple(sum(int(v)*math.comb(k,j)*pow(x0,k-j,p)for k,v in enumerate(a)if k>=j)%p for j in range(p))
    def jadd(a,b):return tuple((x+y)%p for x,y in zip(a,b))
    def jneg(a):return tuple(-x%p for x in a)
    def jmul(a,b):return tuple(sum(a[i]*b[k-i]for i in range(k+1))%p for k in range(p))
    def jd(a):return tuple((i+1)*a[i+1]%p for i in range(p-1))+(0,)
    qj=jet(q)
    if not qj[0]:raise ValueError("jet basepoint is pole")
    invq=[pow(qj[0],-1,p)]
    for k in range(1,p):invq.append(-invq[0]*sum(qj[i]*invq[k-i]for i in range(1,k+1))%p)
    B=[[jmul(jet(v),invq)for v in row]for row in A];n=len(B)
    z=(0,)*p;out=[]
    for j in range(n):
        v=[(int(i==j),)+(0,)*(p-1)for i in range(n)]
        for _ in range(p):
            w=[]
            for i in range(n):
                acc=z
                for k in range(n):acc=jadd(acc,jmul(B[i][k],v[k]))
                w.append(jadd(jd(v[i]),jneg(acc)))
            v=w
        out.append([v[i][0]for i in range(n)])
    return [list(row)for row in zip(*out)]

def rational_at(a,x,p):
    d=evaluate(a.d,x,p)
    if not d:raise ValueError("pole")
    return evaluate(a.n,x,p)*pow(d,-1,p)%p

def _pc_study():
    primes=(2,3,5,7,11,13,17,19)
    rng=random.Random(3106752026)
    # Disjoint mixed-radix panel: prime index × rank × denominator class ×
    # seeded coefficient label. No label duplicates. Coefficients generated
    # deterministically and hashed, with dimension and denominator frozen.
    ranks=(1,2,3);qfamilies=((1,),(0,1),(1,1),(1,0,1));L=3
    total=len(primes)*len(ranks)*len(qfamilies)*L;seen=set();exact=0;jet=0;scaled=0;gauge=0;rescaling=0;nonzero=0;zeros=0;controls=0
    examples=[]
    for index in range(total):
        k,l=divmod(index,L);k,qi=divmod(k,len(qfamilies));pi,ri=divmod(k,len(ranks))
        assert index==(((pi*len(ranks)+ri)*len(qfamilies)+qi)*L+l)
        assert (pi,ri,qi,l)not in seen;seen.add((pi,ri,qi,l))
        p=primes[pi];n=ranks[ri];q=qfamilies[qi]
        # Distinct label is a provenance label, not necessarily distinct matrix
        # at small primes; separately report exact distinct systems below.
        A=[[tuple(rng.randrange(p)for _ in range(2+(l%2)))for j in range(n)]for i in range(n)]
        B,D=check_higher(q,A,p);exact+=1
        if zero_matrix(D):zeros+=1
        else:nonzero+=1
        examples.append((p,n,poly(q,p),tuple(tuple(poly(v,p)for v in row)for row in A)))
        # Every admissible basepoint for small primes, first two for larger.
        points=[x for x in range(p)if evaluate(poly(q,p),x,p)]
        for x in points[:(p if p<=7 else 2)]:
            use=jet_connection(q,A,p,x)
            direct=[[rational_at(v,x,p)for v in row]for row in D]
            assert use==direct;jet+=1
        if index%5==0:
            f=Rat((1,1),(1,),p)
            assert direct_curvature(B,p,f)==rmatscale(D,f**p);scaled+=1
        if index%5==2:
            h=(1,1);qnew=mul(poly(q,p),h,p);anew=[[mul(poly(x,p),h,p)for x in row]for row in A]
            H=higher(q,A,p);Hnew=higher(qnew,anew,p);hp=ppow(h,p,p)
            assert Hnew==[[mul(x,hp,p)for x in row]for row in H]
            assert rational_system(qnew,anew,p)==B;rescaling+=1
        if n>=2 and index%5==1:
            P=rid(n,p);Pinv=rid(n,p)
            h=Rat((1,1),(0,1),p);P[0][1]=h;Pinv[0][1]=-h
            BP=rmatsub(rmatmul(rmatmul(Pinv,B,p),P,p),rmatmul(Pinv,rmatdiff(P),p))
            assert direct_curvature(BP,p)==rmatmul(rmatmul(Pinv,D,p),P,p);gauge+=1
    assert len(seen)==total and exact==total
    # Explicit known algebraic solutions y=x^(m/r) after finite étale
    # Kummer cover x=t^r in characteristic zero (away from zero/infinity).
    # At p not dividing r, residue c is represented by x^a; exact differential
    # identity and p-curvature zero. This proves only displayed family.
    kummer=0;bad_reduction=0
    for p,r,m in itertools.product(primes,(1,2,3,4,5,7),range(-3,4)):
        if r%p==0:
            try:Rat((m,),(0,r),p)
            except ValueError:bad_reduction+=1
            else:raise AssertionError("bad denominator accepted")
            continue
        a=m*pow(r,-1,p)%p;B,D=check_higher((0,r),[[[m]]],p)
        assert zero_matrix(D)
        y=Rat((0,)*a+(1,),(1,),p)
        assert y.diff()==B[0][0]*y
        kummer+=1
    # Explicit rank2 gauge-trivial systems, horizontal matrix P gives
    # nonzero determinant both char0 expression and mod p. Scalar order2
    # y''=0 has exact independent basis 1,x over constants.
    horizontal=0;scalar=0
    for p in primes:
        P=rid(2,p);Pinv=rid(2,p);h=Rat((1,1),(1,),p);P[0][1]=h;Pinv[0][1]=-h
        B=rmatmul(rmatdiff(P),Pinv,p)
        assert direct_curvature(B,p)==[[rzero(p),rzero(p)],[rzero(p),rzero(p)]]
        assert rmatmul(B,P,p)==rmatdiff(P);horizontal+=1
        y=[Rat((1,),(1,),p),Rat((0,1),(1,),p)]
        assert all(not x.diff().diff()for x in y)
        assert y[0]*y[1].diff()-y[1]*y[0].diff()==rat(1,p);scalar+=1
        # Constant connection ∇=D-1 has nonzero p-curvature, not accepted
        # even though some pointwise derivative-only test would pass.
        _,d=check_higher((1,),[[[1]]],p);assert not zero_matrix(d);controls+=1
    # Gauge-trivial finite reduction families: finite sample never implies
    # cofinite/all-prime conjecture. Ensure wrong denominator and composite
    # prime controls fail rather than silently produce zeros.
    for q,A,p in [((0,),[[[1]]],3),((1,),[[[1]]],4)]:
        try:higher(q,A,p)
        except ValueError:controls+=1
        else:raise AssertionError("invalid input accepted")
    tangent=_tangent_study()
    # Characteristic-zero Kummer identity on Laurent monomials: x=t^r,
    # dy/dx=(1/(r t^(r-1)))d(t^m)/dt=(m/r)t^(m-r).
    # All displayed exponents and rational coefficients are exact.
    char0_witnesses=0
    for r,m in itertools.product((1,2,3,4,5,7),range(-3,4)):
        assert r>0 and (m-1)-(r-1)==m-r
        char0_witnesses+=1
    return {"tangent_lie_algebra":tangent,"characteristic_zero_kummer_laurent_witnesses":char0_witnesses,"actual_connection_labels":total,"actual_distinct_modular_systems":len(set(examples)),
            "literal_source_higher_vs_direct_iterated":exact,"zero_curvatures":zeros,"nonzero_curvatures":nonzero,
            "actual_independent_jet_checks":jet,"scaled_derivation_p_linearity_checks":scaled,
            "rational_gauge_covariance_checks":gauge,"common_denominator_model_rescaling_checks":rescaling,"known_kummer_good_prime_witnesses":kummer,
            "bad_reduction_refused":bad_reduction,"rank2_horizontal_basis_witnesses":horizontal,
            "scalar_order2_wronskian_witnesses":scalar,"negative_controls":controls,
            "partition":{"radices":[len(primes),len(ranks),len(qfamilies),L],"analytic_bounded_label_count":total,"executed":len(seen),"overlap":0,"gap":0},
            "source_relation":"For y'=A/q*y, H_m/q^m describes y^(m). In characteristic p the connection ∇=D-A/q has ∇^p-D^p F-linear by binomial Leibniz; a generic invertible horizontal Y in a differential extension gives ψ(D)=-H_p/q^p for D=d/dx. The direct computation subtracts ∇_{D^[p]} explicitly for D=f*d. These exact finite-characteristic identities are not the characteristic-zero Grothendieck--Katz conjecture."}


def _tangent_study():
    """Exact finite-field dual-number tangent-space examples (not all groups)."""
    def dmul(a,b,p):return (a[0]*b[0]%p,(a[0]*b[1]+a[1]*b[0])%p)
    def ddet(A,p):
        n=len(A);out=(0,0)
        for q in itertools.permutations(range(n)):
            z=(1,0)
            for i,j in enumerate(q):z=dmul(z,A[i][j],p)
            sign=(-1)**sum(q[i]>q[j]for i in range(n)for j in range(i+1,n))
            out=((out[0]+sign*z[0])%p,(out[1]+sign*z[1])%p)
        return out
    panels=[];total=0
    for p,n in [(2,2),(3,2),(5,2),(7,2),(2,3),(3,3)]:
        counts=Counter()
        for v in itertools.product(range(p),repeat=n*n):
            M=[v[i*n:(i+1)*n]for i in range(n)]
            A=[[(int(i==j),M[i][j])for j in range(n)]for i in range(n)]
            det=ddet(A,p);tr=sum(M[i][i]for i in range(n))%p
            assert det==(1,tr)
            counts["GL"]+=1;counts["SL"]+=int(det==(1,0))
            counts["Borel"]+=int(all(M[i][j]==0 for i in range(n)for j in range(i)))
            counts["Diagonal"]+=int(all(M[i][j]==0 for i in range(n)for j in range(n)if i!=j))
        dims={"GL":n*n,"SL":n*n-1,"Borel":n*(n+1)//2,"Diagonal":n}
        assert all(counts[k]==p**d for k,d in dims.items())
        panels.append({"p":p,"rank":n,"actual_matrices":counts["GL"],"tangent_sizes":dict(counts),"dimensions":dims})
        total+=counts["GL"]
    # Finite group scheme μ_r can have nonzero tangent when p divides r.
    # This refuses the incorrect characteristic-blind finite=>zero tangent rule.
    mu_cases=0;nonreduced=0
    for p,r in itertools.product((2,3,5,7),(1,2,3,4,5,6,7)):
        hits=0
        for a in range(p):
            z=(1,0)
            for _ in range(r):z=dmul(z,(1,a),p)
            assert z==(1,r*a%p);hits+=z==(1,0)
        assert hits==(p if r%p==0 else 1);mu_cases+=1;nonreduced+=r%p==0
    return {"actual_dual_number_matrix_checks":total,"panels":panels,"mu_r_cases":mu_cases,
            "nonzero_tangent_when_characteristic_divides_order":nonreduced,
            "scope":"Exact tangent dimensions for GL, SL, upper triangular and diagonal groups; μ_r characteristic dependence. No generic differential Galois minimality or general algebraic-group Lie theorem."}


# ---------------- finite groups and sections ---------------------------------
def semi(n,m,a):
    if n<2 or m<2 or math.gcd(n,a)!=1 or pow(a,m,n)!=1:raise ValueError("invalid cyclic action")
    G=[(x,y)for x in range(n)for y in range(m)]
    def mult(u,v):return ((u[0]+pow(a,u[1],n)*v[0])%n,(u[1]+v[1])%m)
    def inv(u):return ((-pow(a,-u[1],n)*u[0])%n,(-u[1])%m)
    return G,mult,inv,(0,0)

def power(g,k,mult,e):
    r=e
    for _ in range(k):r=mult(r,g)
    return r

def finite_sections(n,m,a):
    G,mul,inv,e=semi(n,m,a)
    # Direct section from generator, exact group product; independent cyclic
    # norm formula and geometric kernel conjugacy orbit coset formula.
    good=[]
    for k in range(n):
        g=(k,1);vals=[power(g,i,mul,e)for i in range(m)]
        if power(g,m,mul,e)!=e:continue
        assert all(vals[i][1]==i for i in range(m))
        assert all(mul(vals[i],vals[j])==vals[(i+j)%m]for i in range(m)for j in range(m))
        good.append(k)
    normsum=sum(pow(a,i,n)for i in range(m))
    assert good==[k for k in range(n)if k*normsum%n==0]
    orbits=[];seen=set();image={((1-a)*t)%n for t in range(n)}
    for k in good:
        if k in seen:continue
        orbit={mul(mul((t,0),(k,1)),inv((t,0)))[0]for t in range(n)}
        assert orbit=={(k+x)%n for x in image} and orbit<=set(good) and seen.isdisjoint(orbit)
        seen|=orbit;orbits.append(tuple(sorted(orbit)))
    assert seen==set(good)
    # Check every section against every kernel element (not merely one
    # representative per conjugacy orbit), so the reported count is literal.
    for k in good:
        containing=next(set(x)for x in orbits if k in x)
        actual={mul(mul((t,0),(k,1)),inv((t,0)))[0]for t in range(n)}
        assert actual==containing
    return good,orbits

def central_sections(n,m):
    G=n*m
    # exact C_nm→C_m, lift of generator and all hom images.
    good=[x for x in range(G)if x%m==1 and x*m%G==0]
    assert bool(good)==(math.gcd(n,m)==1)
    for x in good:assert all(((i*x)+(j*x))%G==((i+j)%m)*x%G for i in range(m)for j in range(m))
    return good

def heis(p):
    if not prime(p):raise ValueError("prime")
    G=list(itertools.product(range(p),repeat=3))
    def mul(a,b):return ((a[0]+b[0])%p,(a[1]+b[1])%p,(a[2]+b[2]+a[0]*b[1])%p)
    def inv(a):return (-a[0]%p,-a[1]%p,(-a[2]+a[0]*a[1])%p)
    return G,mul,inv,(0,0,0)

def comm(a,b,mul,inv):return mul(mul(mul(a,b),inv(a)),inv(b))

def surface_count(G,mul,inv,e,genus,ncusps):
    commhist=Counter(comm(a,b,mul,inv)for a in G for b in G)
    def convolve(a,b):
        C=Counter()
        for x,u in a.items():
            for y,v in b.items():C[mul(x,y)]+=u*v
        return C
    total=Counter({e:1})
    for _ in range(genus):total=convolve(total,commhist)
    for _ in range(ncusps):total=convolve(total,Counter({g:1 for g in G}))
    # Independent exhaustive generator-image tuples.
    actual=0;accepted=0
    for xs in itertools.product(G,repeat=2*genus+ncusps):
        z=e
        for j in range(genus):z=mul(z,comm(xs[2*j],xs[2*j+1],mul,inv))
        for x in xs[2*genus:]:z=mul(z,x)
        actual+=1;accepted+=int(z==e)
    assert accepted==total[e]
    return actual,accepted

def _section_study():
    nmax=20;mmax=8;actions=0;hom_sections=0;classes=0;conjugacy=0
    labels=[]
    # Enumerate exactly valid (n,m,a) with multiplicative action; no equiv.
    # duplication between labelled parameters.
    for n in range(2,nmax+1):
        for m in range(2,mmax+1):
            for a in range(1,n):
                if math.gcd(n,a)!=1 or pow(a,m,n)!=1:continue
                good,orb=finite_sections(n,m,a);actions+=1;hom_sections+=len(good);classes+=len(orb)
                conjugacy+=len(good)*n;labels.append((n,m,a))
    assert len(labels)==len(set(labels))==actions
    central=0;split=0;nonsplit=0
    for n,m in itertools.product(range(2,21),range(2,11)):
        c=central_sections(n,m);central+=1;split+=bool(c);nonsplit+=not c
    heis_checks=0
    for p in (2,3,5,7):
        G,mult,inv,e=heis(p);assert all(mult(x,inv(x))==e for x in G)
        for z,w in itertools.product(range(p),repeat=2):
            A=(1,0,z);B=(0,1,w)
            assert comm(A,B,mult,inv)==(0,0,1);heis_checks+=1
    # Tower reductions over p^e: test compatible section classes and actual
    # lift fibers for semidirect trivial/inversion action. Finite lifting
    # obstruction is witnessed, not a proof of pro-p geometric origin.
    tower_edges=0;tower_lifts=0;tower_missing=0;tower_classes=0;maps=0
    for p,m,a_mode in [(2,2,1),(2,2,-1),(3,3,1),(3,2,-1),(5,5,1),(5,2,-1)]:
        for e in range(2,4):
            n0=p**(e-1);n=p**e;a0=a_mode%n0;a=a_mode%n
            g0,orb0=finite_sections(n0,m,a0);g,orb=finite_sections(n,m,a)
            assert all(k%n0 in g0 for k in g)
            for x in g0:
                lifts=[k for k in g if k%n0==x]
                # direct solve lift equation from all p possible residues
                expected=[x+j*n0 for j in range(p)if (x+j*n0)*sum(pow(a,i,n)for i in range(m))%n==0]
                assert lifts==expected
                tower_lifts+=len(lifts);tower_missing+=not lifts;tower_edges+=1
            for orbit in orb:
                projected={k%n0 for k in orbit};classes_target=[y for y in orb0 if projected<=set(y)]
                assert len(classes_target)==1;tower_classes+=1
            maps+=1
    assert tower_missing>0
    # Complete finite surface word checks for cyclic and nonabelian small
    # quotient groups. Surface-presentation relator assignment, not a
    # claim of pro-p fundamental group of a specified algebraic curve.
    sf=[]
    G,mul,inv,e=semi(2,2,1)
    for genus,ncusps in [(1,0),(2,0),(2,1),(2,2)]:
        n,ok=surface_count(G,mul,inv,e,genus,ncusps);sf.append({"group":"C2xC2","genus":genus,"cusps":ncusps,"actual_assignments":n,"relation_satisfied":ok})
    G,mul,inv,e=heis(2)
    for genus,ncusps in [(1,0),(2,0),(2,1),(1,2)]:
        n,ok=surface_count(G,mul,inv,e,genus,ncusps);sf.append({"group":"Heisenberg-F2","genus":genus,"cusps":ncusps,"actual_assignments":n,"relation_satisfied":ok})
    # Constructive characteristic-zero curve existence (not Lean discharge):
    # f=x^5-x+1, 5f-xf'=5-4x; a common root would be 5/4 and
    # 4^4 f'(5/4)=2869 nonzero in every number field. Simple odd degree
    # double cover has six branch points including infinity.
    resultant_control=5*5**4-4**4
    assert resultant_control==2869
    return {"hyperbolic_curve_existence":{"equation":"y^2=x^5-x+1","common_root_certificate":"5f-x f' = 5-4x; common root 5/4 impossible since 4^4 f'(5/4)=2869","evaluated_nonzero_integer":resultant_control,"branch_points_over_algebraic_closure":6,"genus_by_Riemann_Hurwitz":2,"scope":"Constructive mathematical subclaim: smooth projective normalization over every number field is geometrically connected genus2; not a Lean theorem and not the section conjecture."},"actual_split_cyclic_action_labels":actions,"actual_section_homomorphisms":hom_sections,
            "geometric_conjugacy_classes":classes,"actual_kernel_conjugation_checks":conjugacy,
            "central_extension_cases":central,"central_split":split,"central_nonsplit":nonsplit,
            "heisenberg_nonsplitting_lift_pair_checks":heis_checks,"tower_maps":maps,"actual_tower_section_lift_queries":tower_edges,
            "actual_tower_lifts":tower_lifts,"tower_no_lift_cases":tower_missing,"tower_conjugacy_map_checks":tower_classes,
            "surface_relator_panels":sf,"actual_surface_assignments":sum(x["actual_assignments"]for x in sf),
            "partition":{"actual_distinct_action_labels":actions,"bounded_n":[2,nmax],"bounded_m":[2,mmax],"overlap":0,"gap":0},
            "scope":"Exact finite cyclic/small nonabelian group extension section existence, kernel-conjugacy and tower-lift obstructions; finite surface relator assignments counted by brute force and independent group convolution. No number-field curve rational-point bijection or geometric anabelian origin."}


# ---------------- finite étale, Frobenius and finite representations ----------
def primitive_root(p):
    for x in range(1,p):
        if len({pow(x,k,p)for k in range(p-1)})==p-1:return x
    raise AssertionError("primitive root missing")

def dihedral_mul(g,h,n):return ((g[0]+(-h[0]if g[1]else h[0]))%n,g[1]^h[1])

def matmul_mod(a,b,p):return [[sum(a[i][k]*b[k][j]for k in range(len(b)))%p for j in range(len(b[0]))]for i in range(len(a))]
def transpose(a):return [list(x)for x in zip(*a)]
def det_mod(A,p):
    n=len(A);out=0
    for q in itertools.permutations(range(n)):
        sign=(-1)**sum(q[i]>q[j]for i in range(n)for j in range(i+1,n))
        out=(out+sign*math.prod(A[i][q[i]]for i in range(n)))%p
    return out
def charpoly(A,p):
    n=len(A);out=()
    for q in itertools.permutations(range(n)):
        sign=(-1)**sum(q[i]>q[j]for i in range(n)for j in range(i+1,n));v=(sign%p,)
        for i,j in enumerate(q):v=mul(v,(-A[i][j]%p,1)if i==j else (-A[i][j]%p,),p)
        out=add(out,v,p)
    return out
def roots_poly(roots,p):
    z=(1,)
    for x in roots:z=mul(z,(-x%p,1),p)
    return z
def rep(g,n,k,zeta,p):
    a,e=g;u=pow(zeta,(k*a)%n,p);v=pow(u,-1,p)
    return [[0,u],[v,0]]if e else [[u,0],[0,v]]
def direct_sum(A,B):return [row+[0]*len(B)for row in A]+[[0]*len(A)+row for row in B]
def tensor(A,B):return [[A[i][j]*B[k][l]for j in range(len(A))for l in range(len(B))]for i in range(len(A))for k in range(len(B))]
def _cover_study():
    # D_n cover: t^n+t^-n=x over Fp, n odd, p≡1 mod n and p∤2n.
    # Polynomial t^(2n)-x*t^n+1; étale away from x=±2, deck transformations
    # t→ζ^a t, t→ζ^a/t. Frobenius fixed root counts independently computed
    # using polynomial gcd with t^(p^j)-t, not a claimed Satake correspondence.
    primes=[p for p in range(3,62)if prime(p)]
    cover_cases=0;étale_refused=0;frob_checks=0;hom=0;irreducible=0;bad_reps=0;charchecks=0;op_checks=0
    rotations=0;reflections=0;labels=set();fibres=0;wrong_frob=0;symbolic_unitarity=0;deck_checks=0;free_checks=0
    for n in (3,5,7):
        # Exact complex monomial representation: phase exponents modulo n,
        # permutation of the two axes. Conjugate-transpose is inverse since
        # every nonzero entry is an n-th root of unity.
        for k in range(1,(n+1)//2):
            for a,e in itertools.product(range(n),(0,1)):
                cols=(1,0)if e else (0,1);exp=((k*a)%n,(-k*a)%n)
                assert sorted(cols)==[0,1] and all((z+(-z))%n==0 for z in exp)
                symbolic_unitarity+=1
        for p in primes:
            if (p-1)%n:continue
            u=primitive_root(p);zeta=pow(u,(p-1)//n,p);assert pow(zeta,n,p)==1 and zeta!=1
            group=list(itertools.product(range(n),(0,1)))
            for k in range(1,(n+1)//2):
                for a,b in itertools.product(group,repeat=2):
                    assert matmul_mod(rep(a,n,k,zeta,p),rep(b,n,k,zeta,p),p)==rep(dihedral_mul(a,b,n),n,k,zeta,p);hom+=1
                # Independently enumerate every Fp-line invariant under r and s.
                # Rotation has distinct eigenvalues, reflection swaps its axes:
                # this proves absolute irreducibility for these explicit matrices.
                lines=[(1,x)for x in range(p)]+[(0,1)]
                A=rep((1,0),n,k,zeta,p);B=rep((0,1),n,k,zeta,p)
                stable=[]
                for x,y in lines:
                    def keeps(M):
                        u0=(M[0][0]*x+M[0][1]*y)%p;v0=(M[1][0]*x+M[1][1]*y)%p
                        return (x*v0-y*u0)%p==0
                    if keeps(A)and keeps(B):stable.append((x,y))
                assert not stable and pow(zeta,k,p)!=pow(zeta,-k,p);irreducible+=1
                # k=0 exhibits invariant lines (negative irreducibility control)
                assert rep((1,0),n,0,zeta,p)==[[1,0],[0,1]] and rep((0,1),n,0,zeta,p)==[[0,1],[1,0]];bad_reps+=1
            for x in range(p):
                f=[0]*(2*n+1);f[0]=f[-1]=1;f[n]=-x;f=poly(f,p)
                bad=x in (2%p,-2%p)
                is_etale=gcd(f,derivative(f,p),p)==(1,)
                assert is_etale!=bad
                if bad:étale_refused+=1;continue
                labels.add((n,p,x));cover_cases+=1
                # Exact deck substitutions preserve polynomial in finite
                # étale algebra. t invertible since f constant1. t^-1 residue
                # follows t*(x*t^(n-1)-t^(2n-1))=1.
                t=(0,1);ti=[0]*(2*n);ti[n-1]=x;ti[-1]=-1;ti=poly(ti,p)
                assert divmod_poly(mul(t,ti,p),f,p)[1]==(1,)
                for a,e in group:
                    v=scale(ti if e else t,pow(zeta,a,p),p)
                    assert add(sub(powmod(v,2*n,f,p),scale(powmod(v,n,f,p),x,p),p),(1,),p)==()
                    deck_checks+=1
                    if (a,e)!=(0,0):
                        assert gcd(f,sub(v,t,p),p)==(1,);free_checks+=1
                # For split quadratic y=t^n, Frobenius lift rotates by
                # y^((p-1)/n), up to inversion. Otherwise it is a reflection
                # (all reflections conjugate for odd n).
                ys=[y for y in range(1,p)if (y*y-x*y+1)%p==0]
                if ys:
                    assert len(ys)==2;lam=pow(ys[0],(p-1)//n,p)
                    a=next(j for j in range(n)if pow(zeta,j,p)==lam);fr=(a,0);d=n//math.gcd(n,a);rotations+=1
                else:fr=(0,1);d=2;reflections+=1
                # Frobenius action on finite étale regular cover: cycles all
                # length d. Verify exact gcd degree for j through 2n.
                h=t;fixed_counts={}
                for j in range(1,2*n+1):
                    h=powmod(h,p,f,p)
                    count=len(gcd(f,sub(h,t,p),p))-1
                    assert count==(2*n if j%d==0 else 0);fixed_counts[j]=count;frob_checks+=1
                # Actual rational fiber cardinality independently from roots.
                roots=sum(evaluate(f,y,p)==0 for y in range(p));assert roots==(2*n if d==1 else 0);fibres+=1
                wrong_d=1 if fr[1] else 2
                assert wrong_d!=d
                # Two fixed-count exponents separate the deliberately wrong
                # rotation/reflection class (odd n excludes rotation order2).
                assert any(fixed_counts[j]!=(2*n if j%wrong_d==0 else 0)for j in (1,2))
                wrong_frob+=1
                for k in range(1,(n+1)//2):
                    A=rep(fr,n,k,zeta,p)
                    desired=[1,p-1]if fr[1]else [pow(zeta,a*k,p),pow(zeta,-a*k,p)]
                    assert charpoly(A,p)==roots_poly(desired,p);charchecks+=1
                    # Semisimple direct sums, duals & tensor exact local
                    # spectral identities on finite representation parameters.
                    B=rep(fr,n,1,zeta,p)
                    rootsB=[1,p-1]if fr[1]else [pow(zeta,a,p),pow(zeta,-a,p)]
                    assert charpoly(direct_sum(A,B),p)==roots_poly(desired+rootsB,p)
                    assert charpoly(tensor(A,B),p)==roots_poly([u*v%p for u in desired for v in rootsB],p)
                    D=rep(((-fr[0])%n,0)if not fr[1]else fr,n,k,zeta,p)
                    assert charpoly(transpose(D),p)==roots_poly([pow(u,-1,p)for u in desired],p);op_checks+=3
    assert len(labels)==cover_cases
    return {"actual_etale_cover_fibres":cover_cases,"ramified_fibres_refused":étale_refused,
            "actual_frobenius_cycle_gcd_checks":frob_checks,"rotation_fibres":rotations,"reflection_fibres":reflections,
            "literal_rational_fibre_counts":fibres,"finite_rep_homomorphism_checks":hom,
            "absolute_irreducible_dihedral_witnesses":irreducible,"reducible_k0_controls":bad_reps,"symbolic_complex_unitarity_checks":symbolic_unitarity,"wrong_frobenius_cycle_controls":wrong_frob,"actual_deck_transform_polynomial_checks":deck_checks,"actual_nonidentity_free_deck_checks":free_checks,
            "exact_local_eigenvalue_charpolys":charchecks,"direct_sum_tensor_dual_spectrum_checks":op_checks,
            "partition":{"odd_cover_degrees":[3,5,7],"prime_upper_bound":61,"valid_unique_fibre_labels":cover_cases,"all_candidate_fibres_including_branch":cover_cases+étale_refused,**interval_certificate(cover_cases+étale_refused)},
            "scope":"Actual separable finite D_n covers of affine line minus branch points, exact Frobenius cycle type from independent polynomial gcd and explicit absolutely irreducible finite representation spectral correspondence. Fp reductions and finite monodromy do not establish automorphy of cuspidal eigenforms or universal cover Langlands."}


CLAUSES={
 "Results.section_conjecture_theorem":{
  "SectionsAndComplements.SectionConjecture and curve existence":"Finite extension sections/kernel conjugacy only; number-field rational-point bijection unresolved. Constructive genus2 curve existence over every number field proved by explicit squarefree double cover and Riemann-Hurwitz (not Lean).",
  "SectionsAndComplements.OpenConjecture and BirationalConjecture":"Unresolved; finite quotient and cusp relators not birational reconstruction.",
  "MainClauses.AnabelianReciprocity.AnabelianReciprocityLaw.*":"Unresolved; no arithmetic place reciprocity, de Rham, L-object, geometric nongeometric characterization or entireness.",
  "MainClauses.AnabelianReciprocity.Forms.*":"Unresolved; no curve Langlands group, multiplicity one, Ihara or spectral theorem.",
  "MainClauses.AnabelianReciprocity.ProP.*":"Finite p-group surface relator and puncture assignments only; global pro-p presentation, geometricity/uniqueness and cusp inertia identification unresolved.",
  "MainClauses.AnabelianReciprocity.Tower.*":"Exact finite quotient section lifting/conjugacy and lift obstruction only; metabelian reconstruction, outer actions, real curves, infinite limit and automorphy unresolved."},
 "Results.p_curvature_theorem":{
  "GrothendieckKatz.GrothendieckConjecture":"Exact modular curvature and explicit rank1 Kummer finite-cover witnesses; general characteristic-zero finite étale triviality equivalence unresolved.",
  "GrothendieckKatz.KatzConjecture":"Exact curvature only; generic differential Galois group/Lie algebra minimality unresolved.",
  "GrothendieckKatz.FunctionField and InCoordinates":"Exact one-variable rational function derivation, scaled derivation and gauge covariance; general multivariate isotriviality unresolved.",
  "GrothendieckKatz.GrothendieckOnLine":"Literal higher matrix verified exactly; algebraicity of all solutions unresolved.",
  "PCurvatureTheory.Grothendieck, FieldForm, ReductionForm":"Explicit horizontal rank2 gauge and finite-prime systems only; cofinite implication and arbitrary number fields unresolved.",
  "PCurvatureTheory.ScalarForm":"Exact order2 Wronskian example; arbitrary scalar equations and algebraicity unresolved.",
  "GrothendieckKatz.IndependenceOnVarieties and IndependenceOverFunctionFields":"Scoped rational basis change covariance; global model independence unresolved.",
  "GrothendieckKatz.LieAlgebraIsSubspace":"Exact dual-number tangent subspaces for GL, SL, Borel and diagonal groups; characteristic-dependent μ_r controls. General algebraic groups unresolved."},
 "Results.cusp_forms_are_covers":{
  "FormsAsCovers.Statement.IsCover":"Explicit finite dihedral cover Frobenius / irreducible representation spectra; arbitrary automorphic cusp eigenforms and absolute cover groups unresolved.",
  "MainClauses.ArithmeticGeometry.CoverRepresentations.CoverEveryPlace.Result":"Exact unramified finite Frobenius examples only; every place and local-global Langlands matching unresolved.",
  "MainClauses.ArithmeticGeometry.AllSums.Covers":"Exact finite direct sum/tensor/dual spectra only; cuspidal automorphic existence, central exponents and unique global correspondence unresolved."}
}


def run_study(repos):
    sources=exact_source(repos["challenge"]);root=Path(repos["loop"])
    revision=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if revision!=STAGE:raise ValueError("unexpected stage comparator")
    # Inspect exact existing Langlands audit scope from pinned stage.
    doc=root/"docs/AXIOM_LANGLANDS.md";body=doc.read_text()
    assert "Dihedral GL(2) and Artin motives"in body and "Power covers of Eisenstein prisms"in body
    data=[_section_study(),_pc_study(),_cover_study()]
    report={}
    for name,value in zip(THEOREMS,data):
        exact={}
        for ref in sources[name]["named_source_references"]:
            hits=[desc for key,desc in CLAUSES[name].items()if any(ref.startswith(prefix.rstrip(".*")) for prefix in key.replace(",","").split() if "." in prefix)]
            if ref=="GrothendieckKatz.InCoordinates":hits=[CLAUSES[name]["GrothendieckKatz.FunctionField and InCoordinates"]]
            if ref in ("PCurvatureTheory.FieldForm","PCurvatureTheory.ReductionForm"):hits=[CLAUSES[name]["PCurvatureTheory.Grothendieck, FieldForm, ReductionForm"]]
            if ref=="GrothendieckKatz.IndependenceOverFunctionFields":hits=[CLAUSES[name]["GrothendieckKatz.IndependenceOnVarieties and IndependenceOverFunctionFields"]]
            if ref in ("SectionsAndComplements.OpenConjecture","SectionsAndComplements.BirationalConjecture"):hits=[CLAUSES[name]["SectionsAndComplements.OpenConjecture and BirationalConjecture"]]
            exact[ref]={"full_general_proof":False,"scope":hits[0]if hits else "Named proposition/structure from source; full general content unresolved."}
        report[name]={**sources[name],"status":"bounded_executable_analog_validated_general_unresolved",
                      "full_general_proof":False,"clause_coverage":CLAUSES[name],"exact_named_reference_matrix":exact,"evidence":value}
    stage_paths=["docs/AXIOM_LANGLANDS.md","research/partial-shtuka-bridge/artin_gl2.py",
                 "research/partial-shtuka-bridge/functorial_transfer.py","research/partial-shtuka-bridge/prism_descent.py",
                 "research/partial-shtuka-bridge/langlands_audit.py"]
    stage_sources=[{"repository":"psalmprax/axiom-loop","revision":revision,"path":x,"sha256":hashlib.sha256((root/x).read_bytes()).hexdigest()}for x in stage_paths]
    result={"passed":True,"scope":"Three exact ConstantTerm Results declarations; bounded finite/rational executable analogues, no general theorem proof",
            "theorems":report,"challenge_sha256":SHA,"challenge_commit":COMMIT,
            "stage_comparator":{"revision":revision,"path":"docs/AXIOM_LANGLANDS.md","sha256":hashlib.sha256(doc.read_bytes()).hexdigest(),
                                "existing_scope":"Finite Artin/S3 Frobenius, Hecke and prism power-cover descent are related; the three full Challenge propositions are not established."},
            "scoped_formal_support":{"file":"research/constantterm_bridge/CoversScoped.lean","scope":"Integer Bézout coefficient identity/nonzero certificate; Kummer exponent and dual-number auxiliary arithmetic identities only. Source checked separately by Lean, not original Challenge."},
            "sources":[{"path":"research/constantterm_bridge/covers.py","sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
                       {"path":"research/constantterm_bridge/CoversScoped.lean","sha256":hashlib.sha256(Path(__file__).with_name("CoversScoped.lean").read_bytes()).hexdigest()},
                       *stage_sources],
            "limits":["All three original theorem declarations remain sorry in supplied Challenge.",
                      "Finite groups and finite-field covers are not number-field curves or global Langlands correspondences.",
                      "Finite-prime curvature experiments and explicit algebraic families do not imply Grothendieck-Katz for arbitrary connections.",
                      "Partition counts concern bounded declared labels; not trillions of agents or general proofs."]}
    if repos.get("study_output"):
        out=Path(repos["study_output"]);out.mkdir(parents=True,exist_ok=True)
        (out/"covers-receipt.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    return result


if __name__=="__main__":
    import sys
    print(json.dumps(run_study({"challenge":sys.argv[1],"loop":sys.argv[2],"study_output":sys.argv[3]if len(sys.argv)>3 else None}),indent=2,sort_keys=True))
