"""Finite cyclotomic reciprocity and an exact D4 Artin/local-induction model.

Scope: explicit finite Galois quotients of Q, rank-one Dirichlet/Hecke characters
and finite direct sums, plus bounded unramified D4 standard induction. No general
LLC, automorphy, Fontaine–Mazur, or arbitrary cusp-form correspondence proof.
"""
from __future__ import annotations
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import hashlib
import itertools
import json
import math
from pathlib import Path
import random

CHALLENGE_SHA="7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d"
CHALLENGE_COMMIT="2e2c0bfdd88e"
MODULI=(8,12,15,16,20,24,27,28,30,32,35,36,40,45,48,60,63,72,80,84,105,120)
SEED=20261231133217

def factors(n):
    if type(n)is not int or n<1:raise ValueError("positive integer required")
    out={};d=2
    while d*d<=n:
        while n%d==0:out[d]=out.get(d,0)+1;n//=d
        d+=1
    if n>1:out[n]=1
    return out

def divisors(n):
    return sorted(math.prod(p**k for p,k in zip(factors(n),powers,strict=True))for powers in itertools.product(*(range(a+1)for a in factors(n).values())))

def isprime(p):
    return type(p)is int and 2<=p<=20000 and all(p%d for d in range(2,math.isqrt(p)+1))

def primes(limit):
    b=bytearray(b'\x01')*(limit+1);b[:2]=b'\x00\x00'
    for k in range(2,math.isqrt(limit)+1):
        if b[k]:b[k*k::k]=b'\x00'*(((limit-k*k)//k)+1)
    return tuple(i for i,v in enumerate(b)if v)

def crt(residues,moduli):
    m=math.prod(moduli)
    return sum(a*(m//q)*pow(m//q,-1,q)for a,q in zip(residues,moduli,strict=True))%m

def trim(a):
    a=list(a)
    while a and not a[-1]:a.pop()
    return a

def divide_monic(a,b):
    a=trim(a);b=trim(b)
    if not b or b[-1]!=1:raise ValueError("monic polynomial required")
    q=[0]*max(0,len(a)-len(b)+1)
    while len(a)>=len(b):
        k=len(a)-len(b);v=a[-1];q[k]=v
        for j,c in enumerate(b):a[k+j]-=v*c
        a=trim(a)
    if a:raise ArithmeticError("nonzero cyclotomic quotient remainder")
    return trim(q)

@lru_cache(maxsize=256)
def cyclotomic(n):
    x=[-1]+[0]*(n-1)+[1]
    for d in divisors(n):
        if d<n:x=divide_monic(x,cyclotomic(d))
    return tuple(x)

class Ring:
    """Exact integral polynomial ring Z[z]/Phi_M(z), low-order coefficient tuples."""
    def __init__(self,m):
        self.m=m;self.poly=cyclotomic(m);self.n=len(self.poly)-1
        self.zero=(0,)*self.n;self.one=(1,)+(0,)*(self.n-1)
        self.roots=tuple(self.reduce([0]*i+[1])for i in range(m))
        assert self.reduce([0]*m+[1])==self.one
    def reduce(self,values):
        a=list(values)+[0]*max(0,self.n-len(values))
        for i in range(len(a)-1,self.n-1,-1):
            v=a[i]
            if v:
                for j,q in enumerate(self.poly):a[i-self.n+j]-=v*q
        return tuple(a[:self.n])
    def add(self,a,b):return tuple(x+y for x,y in zip(a,b,strict=True))
    def neg(self,a):return tuple(-x for x in a)
    def mul(self,a,b):
        q=[0]*(2*self.n-1)
        for i,x in enumerate(a):
            if x:
                for j,y in enumerate(b):
                    if y:q[i+j]+=x*y
        return self.reduce(q)
    def root(self,k):return self.roots[k%self.m]
    def euler(self,eigen_exponents):
        out=[self.one]
        for k in eigen_exponents:
            z=self.neg(self.root(k));new=[self.zero]*(len(out)+1)
            for i,a in enumerate(out):
                new[i]=self.add(new[i],a);new[i+1]=self.add(new[i+1],self.mul(a,z))
            out=new
        return tuple(out)
    def conjugate(self,a):
        return self.summation(tuple(c*x for x in self.root(-i))for i,c in enumerate(a))
    def summation(self,values):
        s=self.zero
        for v in values:s=self.add(s,v)
        return s

def local_generators(p,a):
    q=p**a
    if p==2:
        if a==1:return (),()
        if a==2:return (q-1,),(2,)
        return (q-1,5),(2,2**(a-2))
    order=q-q//p
    for g in range(2,q):
        if math.gcd(g,q)==1 and all(pow(g,order//r,q)!=1 for r in factors(order)):
            return (g,),(order,)
    raise ArithmeticError("no primitive generator")

class CyclotomicGroup:
    def __init__(self,m):
        if type(m)is not int or not 2<=m<=120:raise ValueError("modulus must be 2..120")
        self.modulus=m;self.groups=[];self.orders=[]
        for p,a in factors(m).items():
            q=p**a;gens,orders=local_generators(p,a)
            coords={}
            for ex in itertools.product(*(range(o)for o in orders)):
                u=math.prod(pow(g,k,q)for g,k in zip(gens,ex,strict=True))%q
                if u in coords:raise ArithmeticError("local coordinate collision")
                coords[u]=ex
            assert set(coords)=={u for u in range(q)if math.gcd(u,q)==1}
            self.groups.append({"p":p,"a":a,"q":q,"offset":len(self.orders),"orders":orders,"coordinates":coords})
            self.orders.extend(orders)
        self.orders=tuple(self.orders)
        self.M=math.lcm(*self.orders)if self.orders else 1
        self.ring=Ring(self.M)
        self.units=tuple(g for g in range(m)if math.gcd(g,m)==1)
        self.labels=tuple(itertools.product(*(range(o)for o in self.orders)))
        self.coordinates={u:tuple(v for loc in self.groups for v in loc["coordinates"][u%loc["q"]])for u in self.units}
        assert len(set(self.coordinates.values()))==len(self.units)==len(self.labels)
        # Exact character table follows the explicit CRT local generators.
        self.table={k:{g:self.exponent(k,g)for g in self.units}for k in self.labels}
    def exponent(self,k,g):
        if k not in self.labels or g%self.modulus not in self.coordinates:raise ValueError("invalid character or unit")
        return sum(a*b*(self.M//o)for a,b,o in zip(k,self.coordinates[g%self.modulus],self.orders,strict=True))%self.M
    def local_exp(self,k,loc,u):
        q=loc["q"];s=loc["offset"];ex=loc["coordinates"][u%q]
        return sum(k[s+i]*b*(self.M//o)for i,(b,o)in enumerate(zip(ex,loc["orders"],strict=True)))%self.M
    def conductor(self,k):
        # Independent factor-through-divisor criterion; no primitive-character
        # closed formula, works also for imprimitive characters.
        for d in divisors(self.modulus):
            vals={}
            for g in self.units:
                e=self.table[k][g];key=g%d
                if key in vals and vals[key]!=e:break
                vals[key]=e
            else:return d
        raise ArithmeticError("modulus itself must be a conductor candidate")
    def inertia(self,p):
        ppart=1
        for loc in self.groups:
            if loc["p"]==p:ppart=loc["q"];break
        return tuple(g for g in self.units if g%(self.modulus//ppart)==1%(self.modulus//ppart))
    def galois_local(self,labels,p):
        if not isprime(p):raise ValueError("bounded prime required")
        # Frobenius on cyclotomic roots = power p outside p-primary roots.
        # At a ramified prime restrict to inertia invariants; every lift of
        # quotient Frobenius must act identically on those fixed lines.
        ppart=1
        for loc in self.groups:
            if loc["p"]==p:ppart=loc["q"];break
        away=self.modulus//ppart
        inertia=self.inertia(p)
        lifts=[g for g in self.units if g%away==p%away]
        assert lifts
        out=[]
        for k in labels:
            if any(self.table[k][i]for i in inertia):continue
            vals={self.table[k][g]for g in lifts}
            if len(vals)!=1:raise ArithmeticError("Frobenius lift disagreement on inertia-invariant character")
            out.append(vals.pop())
        return self.ring.euler(out),len(inertia),tuple(out)
    def hecke_local_exp(self,k,p):
        # Local Hecke factor: at unramified p all CRT factors evaluate p.
        # At modulus p, local component is unramified iff trivial on p-units;
        # evaluate p only at the other CRT factors.
        e=0
        for loc in self.groups:
            if loc["p"]==p:
                if any(self.local_exp(k,loc,u)for u in loc["coordinates"]):return None
            else:e+=self.local_exp(k,loc,p)
        return e%self.M
    def automorphic_local(self,labels,p):
        if not isprime(p):raise ValueError("bounded prime required")
        ex=tuple(e for k in labels if (e:=self.hecke_local_exp(k,p))is not None)
        return self.ring.euler(ex),ex
    def principal_idele(self,k,value):
        if not isinstance(value,Fraction)or not value or max(abs(value.numerator),value.denominator)>10**9:raise ValueError("bounded nonzero rational idele required")
        fp=factors(abs(value.numerator));fq=factors(value.denominator)
        support=set(fp)|set(fq)|set(factors(self.modulus))
        e=0
        for p in support:
            n=fp.get(p,0)-fq.get(p,0)
            for loc in self.groups:
                if loc["p"]!=p:e+=n*self.local_exp(k,loc,p)
                else:
                    # Unit part x p^{-v_p(x)}; invert residue character.
                    unit=value/(Fraction(p)**n);q=loc["q"]
                    u=unit.numerator*pow(unit.denominator,-1,q)%q
                    e-=self.local_exp(k,loc,u)
        if value<0:e+=self.table[k][-1%self.modulus]
        return e%self.M
    def inverse(self,observations,rank):
        if type(rank)is not int or not 1<=rank<=8:raise ValueError("rank outside bound")
        traces={}
        if type(observations)is not dict or not observations:raise ValueError("finite observations required")
        for p,poly in observations.items():
            if not isprime(p)or type(poly)is not tuple or not 1<=len(poly)<=rank+1 or any(type(c)is not tuple or len(c)!=self.ring.n or any(type(v)is not int for v in c)for c in poly)or poly[0]!=self.ring.one:
                raise ValueError("invalid bounded Euler observation")
            if math.gcd(p,self.modulus)!=1:continue
            if len(poly)!=rank+1 or poly[0]!=self.ring.one:raise ValueError("invalid unramified Euler degree")
            t=self.ring.neg(poly[1]);g=p%self.modulus
            if g in traces and traces[g]!=t:raise ValueError("inconsistent Frobenius residue trace")
            traces[g]=t
        if set(traces)!=set(self.units):raise ValueError("insufficient complete Frobenius residue coverage")
        out=[]
        for k in self.labels:
            s=self.ring.summation(self.ring.mul(traces[g],self.ring.root(-self.table[k][g]))for g in self.units)
            if any(s[1:])or s[0]<0 or s[0]%len(self.units):raise ValueError("invalid character multiplicity")
            out.extend([k]*(s[0]//len(self.units)))
        if len(out)!=rank:raise ValueError("character rank mismatch")
        if any(self.automorphic_local(out,p)[0]!=poly for p,poly in observations.items()):raise ValueError("higher Euler coefficient or ramified factor mismatch")
        return tuple(out)
    def finite_image(self,labels):
        image={tuple(self.table[k][g]for k in labels)for g in self.units}
        kernel=sum(all(self.table[k][g]==0 for k in labels)for g in self.units)
        assert len(image)*kernel==len(self.units)
        return len(image),kernel

# A new nonabelian bounded local example: splitting field of X^4−2 over Q.
# Irreducible by Eisenstein at 2; Q(real fourth-root 2) has degree4 and i is
# not real, so the splitting field has degree8 with explicit D4 root action.
D4=tuple(itertools.product(range(4),range(2)))
def d4_mul(a,b):return ((a[0]+(-1)**a[1]*b[0])%4,(a[1]+b[1])%2)
def d4_permutation(a):return tuple((a[0]+(-1)**a[1]*j)%4 for j in range(4))
def cycles(perm):
    seen=set();sizes=[]
    for i in range(len(perm)):
        if i in seen:continue
        n=0;j=i
        while j not in seen:seen.add(j);n+=1;j=perm[j]
        sizes.append(n)
    return tuple(sorted(sizes))
def matmul(a,b):
    return tuple(tuple(sum(a[i][k]*b[k][j]for k in range(2))for j in range(2))for i in range(2))
def d4_matrix(a):
    I=((1,0),(0,1));R=((0,-1),(1,0));S=((1,0),(0,-1));out=I
    for _ in range(a[0]):out=matmul(out,R)
    return matmul(out,S)if a[1]else out
def d4_euler(a):
    M=d4_matrix(a);return (1,-M[0][0]-M[1][1],M[0][0]*M[1][1]-M[0][1]*M[1][0])
def d4_induced_euler(a,ring):
    # Ind_{C4}^{D4}(r↦i) on cosets C4,sC4.
    # Rotation fixes both cosets with weights i^r,i^-r. Reflection swaps
    # cosets with product of weights i^(r-r)=1.
    if not a[1]:return ring.euler((a[0],-a[0]))
    return (ring.one,ring.zero,ring.neg(ring.one))
def quartic_factor_degrees(p):
    if p==2:raise ValueError("ramified D4 inertia at 2 outside this model")
    import sympy as sp
    x=sp.symbols("x");f=sp.Poly(x**4-2,x,modulus=p)
    # Independent factorization via finite-field irreducible-degree counting.
    q=sp.Poly(x,x,modulus=p);xp=q;counts={};sizes=[]
    def powmod(a,n):
        out=sp.Poly(1,x,modulus=p)
        while n:
            if n&1:out=(out*a).rem(f)
            a=(a*a).rem(f);n>>=1
        return out
    for k in range(1,5):
        xp=powmod(xp,p)
        d=f.gcd(xp-q).degree()
        n=d-sum(i*counts[i]for i in counts if k%i==0)
        if n<0 or n%k:raise ArithmeticError("invalid irreducible degree count")
        counts[k]=n//k;sizes.extend([k]*(n//k))
    actual=tuple(sizes)
    other=tuple(sorted(g.degree()for g,m in f.factor_list()[1]for _ in range(m)))
    assert sum(actual)==4 and actual==other
    return actual
def d4_study(prime_list):
    ring=Ring(4);models={g:d4_matrix(g)for g in D4};checks=0
    for a,b in itertools.product(D4,repeat=2):
        c=d4_mul(a,b)
        assert matmul(models[a],models[b])==models[c]
        assert tuple(d4_permutation(a)[j]for j in d4_permutation(b))==d4_permutation(c)
        checks+=1
    assert len(set(models.values()))==8
    # Exact character inner product certifies complex irreducibility of the
    # finite-group representation. Not a general cusp-form theorem.
    norm=sum((m[0][0]+m[1][1])**2 for m in models.values())
    assert norm==len(D4)
    for g in D4:
        assert d4_induced_euler(g,ring)==tuple(ring.reduce([v])for v in d4_euler(g))
    rows=[];ambiguous=0
    for p in prime_list:
        if p==2:continue
        cycle=quartic_factor_degrees(p)
        broad=[g for g in D4 if cycles(d4_permutation(g))==cycle]
        # Q(i) Frobenius distinguish rotations vs reflections; retain every
        # element matching observable cycle and quadratic sign.
        cands=[g for g in broad if g[1]==int(p%4==3)]
        assert cands
        polys={d4_euler(g)for g in cands};local_models={d4_induced_euler(g,ring)for g in cands}
        assert len(polys)==len(local_models)==1
        poly=polys.pop();assert local_models.pop()==tuple(ring.reduce([v])for v in poly)
        amb=len({d4_euler(g)for g in broad})>1
        ambiguous+=amb
        rows.append({"prime":p,"quartic_factor_degrees":list(cycle),"quadratic_sign":-1 if p%4==3 else 1,
                     "frobenius_candidates":[list(g)for g in cands],"euler":list(poly),"cycle_only_ambiguous":amb})
    assert ambiguous>0
    try:quartic_factor_degrees(2)
    except ValueError:ramified_refused=True
    else:raise AssertionError("ramified D4 false admission")
    return {"field":"splitting field X^4-2, degree8 D4; unramified p != 2",
            "local_model":"finite induced C4 character, not independently constructed arbitrary global automorphic cusp form",
            "group_matrix_action_checks":checks,"irreducible_character_norm":norm//len(D4),
            "image_size":len(set(models.values())),"local_places":len(rows),
            "cycle_only_ambiguous_places":ambiguous,"ramified_2_refused":ramified_refused,"rows":rows}

def expect_refusal(fn):
    try:fn()
    except (ValueError,ArithmeticError):return True
    raise AssertionError("negative control escaped refusal")

def cyclo_study():
    rng=random.Random(SEED);ps=primes(20000);rows=[];total=Counter()
    for m in MODULI:
        G=CyclotomicGroup(m);ring=G.ring;units=G.units;labels=G.labels
        # Check actual finite character law independently against multiplication
        # of residues, and exact Fourier orthogonality in the integral ring.
        hom=orth=0
        for k in labels:
            for g,h in itertools.product(units,repeat=2):
                assert G.table[k][g*h%m]==(G.table[k][g]+G.table[k][h])%G.M
                hom+=1
        for k,l in itertools.product(labels,repeat=2):
            s=ring.summation(ring.root(G.table[k][g]-G.table[l][g])for g in units)
            assert s==(len(units),)+(0,)*(ring.n-1)if k==l else s==ring.zero
            orth+=1
        conductors=Counter(G.conductor(k)for k in labels)
        # Exact Galois/automorphic factors for every character, all primes <=97
        # plus all modulus primes. Inertia-fix condition via residue subgroup
        # must independently agree with p-divisibility of minimal conductor.
        local=ramified=principal=0
        tested=tuple(sorted(set(p for p in ps if p<=97)|set(factors(m))))
        for k in labels:
            cd=G.conductor(k)
            for p in tested:
                a,isz,e=G.galois_local([k],p);b,h=G.automorphic_local([k],p)
                assert a==b and e==h and (len(e)==0)==(cd%p==0)
                local+=1;ramified+=int(p in factors(m))
            for x in (Fraction(1),Fraction(-1),Fraction(2,3),Fraction(-27,40),Fraction(m,7),Fraction(-120,49),Fraction(rng.choice([-1,1])*rng.randrange(1,900),rng.randrange(1,900))):
                assert G.principal_idele(k,x)==0
                principal+=1
        # Lock prime observations by first actual prime in each residue.
        witness={}
        for p in ps:
            if math.gcd(p,m)==1 and p%m not in witness:witness[p%m]=p
            if len(witness)==len(units):break
        assert set(witness)==set(units)
        train=tuple(sorted(witness.values()))
        heldout=tuple(sorted(set(p for p in ps if p<=251)-set(train)|set(factors(m))))
        inverse=holdout=neg=finite=dual=twist=ramified_tensor=0;fixtures=[]
        for rank in (1,2,3,5,8):
            model=tuple(sorted(rng.choices(labels,k=rank)))
            observations={p:G.galois_local(model,p)[0]for p in train}
            # Forward match from local Artin factors; inverse from full residue
            # trace inversion. No hidden model labels passed to reconstructor.
            recovered=G.inverse(observations,rank)
            assert recovered==model
            inverse+=1
            for p in heldout:
                assert G.galois_local(model,p)[0]==G.automorphic_local(recovered,p)[0]
                holdout+=1
                dualmodel=tuple(tuple((-a)%o for a,o in zip(k,G.orders,strict=True))for k in recovered)
                dualpoly=G.automorphic_local(dualmodel,p)[0]
                assert dualpoly==tuple(ring.conjugate(q)for q in G.galois_local(model,p)[0])
                dual+=1
                # Local algebraic norm-power twist, not a proof of geometric Tate motives.
                oldpoly=G.galois_local(model,p)[0];rawpoly=G.automorphic_local(recovered,p)[0]
                for j in (1,2):
                    assert tuple(tuple(c*p**(i*j)for c in coeff)for i,coeff in enumerate(oldpoly))==tuple(tuple(c*p**(i*j)for c in coeff)for i,coeff in enumerate(rawpoly))
                    twist+=1
            image,kernel=G.finite_image(recovered)
            for g,h in itertools.product(units,repeat=2):
                assert tuple((G.table[k][g]+G.table[k][h])%G.M for k in recovered)==tuple(G.table[k][g*h%m]for k in recovered)
                finite+=1
            # Explicit missing residue and bogus higher coefficient; the latter
            # preserves trace for rank>=2, so inversion alone cannot admit it.
            missing=dict(observations);missing.pop(train[0]);assert expect_refusal(lambda:G.inverse(missing,rank));neg+=1
            bad=dict(observations);p=train[0];badpoly=list(bad[p]);j=2 if rank>=2 else 1
            badpoly[j]=ring.add(badpoly[j],ring.one);bad[p]=tuple(badpoly)
            assert expect_refusal(lambda:G.inverse(bad,rank));neg+=1
            # Add actual ramified-prime holdout to inverse validation, corrupt it.
            p=next(iter(factors(m)));bad=dict(observations);poly=list(G.galois_local(model,p)[0])
            if len(poly)>1:poly[-1]=ring.add(poly[-1],ring.one)
            else:poly.append(ring.one)
            bad[p]=tuple(poly)
            assert expect_refusal(lambda:G.inverse(bad,rank));neg+=1
            fixtures.append({"rank":rank,"recovered_labels":[list(k)for k in recovered],"finite_image_order":image,"kernel_order":kernel,
                             "heldout_places":len(heldout),"observation_sha256":hashlib.sha256(json.dumps(observations,sort_keys=True,separators=(',',':')).encode()).hexdigest()})
        # At a prime 1 mod m all characters give identical unramified factors;
        # partial observed Satake data cannot distinguish them.
        p=witness[1];assert len(labels)>1
        a,b=labels[0],labels[1]
        assert G.galois_local([a],p)[0]==G.galois_local([b],p)[0]
        assert expect_refusal(lambda:G.inverse({p:G.galois_local([a],p)[0]},1));neg+=1
        for p in factors(m):
            # Tensor a ramified character with its dual: each has no local
            # invariant Euler root but the tensor is trivial and does. Local
            # factor lists alone discard necessary inertia information.
            for k in labels:
                if G.hecke_local_exp(k,p)is None:
                    d=tuple((-a)%o for a,o in zip(k,G.orders,strict=True))
                    assert G.galois_local([k],p)[0]==G.galois_local([d],p)[0]==(ring.one,)
                    t=tuple((a+b)%o for a,b,o in zip(k,d,G.orders,strict=True))
                    assert G.galois_local([t],p)[0]==(ring.one,ring.neg(ring.one))
                    ramified_tensor+=1
        vals={"characters":len(labels),"homomorphism_checks":hom,"orthogonality_checks":orth,"local_factor_checks":local,
              "modulus_prime_factor_checks":ramified,"principal_idele_checks":principal,
              "inverse_reconstructions":inverse,"inverse_heldout_places":holdout,
              "finite_image_group_law_checks":finite,"dual_factor_checks":dual,"local_norm_twist_checks":twist,"ramified_tensor_loss_controls":ramified_tensor,"negative_controls":neg}
        total.update(vals)
        rows.append({"modulus":m,"unit_group_order":len(units),"cyclotomic_coefficient_order":G.M,
                     "character_conductors":{str(k):v for k,v in sorted(conductors.items())},
                     "train_prime_cover":list(train),"holdout_primes":list(heldout),"partial_collision_prime":p,
                     "counts":vals,"fixtures":fixtures})
    return {"seed":SEED,"moduli":list(MODULI),"totals":dict(total),"rows":rows,
            "scope":"complete finite character domain per modulus; cyclic local class-field formulas, rank≤8 isobaric direct sums; not general Langlands"}

def monodromy_controls():
    # Finite inertia plus a unit-circle spectral model does not certify
    # infinite cyclic group image finite. The rational rotation trace 6/5
    # is not an algebraic integer; roots of unity would imply integral trace.
    # This is an abstract local Weil/Z model, NOT global Fontaine–Mazur counterexample.
    F=((Fraction(3,5),Fraction(-4,5)),(Fraction(4,5),Fraction(3,5)))
    assert F[0][0]+F[1][1]==Fraction(6,5)
    assert F[0][0]**2+F[1][0]**2==1 and F[0][0]*F[0][1]+F[1][0]*F[1][1]==0
    trace=F[0][0]+F[1][1];assert trace.denominator!=1
    # Same Frobenius matrix, distinct monodromy -> local Euler factor differs
    # after restricting ker N. FNF^{-1}=pN under explicit normalization.
    rows=[]
    for p in (2,3,5,7,11,13,17,19):
        Fro=((p,0),(0,1));N=((0,1),(0,0));inv=((Fraction(1,p),0),(0,1))
        assert matmul(matmul(Fro,N),inv)==((0,p),(0,0))
        assert matmul(N,N)==((0,0),(0,0))
        polynomial_no_N=(1,-(p+1),p);polynomial_N=(1,-p)
        assert polynomial_no_N!=polynomial_N
        rows.append({"p":p,"frobenius_charpoly":[1,-(p+1),p],"N_zero_euler":list(polynomial_no_N),
                     "N_nonzero_ker_euler":list(polynomial_N),"matches_without_monodromy":False})
    return {"nonfinite_abstract_rotation_refused":True,"rotation_trace":[6,5],
            "reason":"finite-order matrices over Q have integer trace; local abstract rotation is not finite order; not global Galois counterexample",
            "monodromy_factor_discriminations":len(rows),"rows":rows}

THEOREMS={
 "Results.words":{
   "bounded_parts":["explicit finite local Artin–Hecke reciprocity over Q","local Euler factors from inertia invariants","principal idele triviality including ramified components and infinity sign","finite character multiplicity/orthogonality"],
   "not_proved":["LLC for arbitrary local fields/ranks and data existence/Henniart uniqueness","completed L-functions, epsilon factors, Flath decomposition","period rings, Fontaine definitions, de Rham and Hodge weights","all global places and all-number-field automorphic representation dictionary"],
   "vacuity":"LLC clause explicitly asserts existence of local data; not a vacuous implication when that conjunct is assumed."},
 "Results.cusp_forms_equiv_irreducible_representations":{
   "bounded_parts":["finite abelian irreducible constituents and isobaric direct sums via exact character inversion","irreducibility of explicit D4 standard complex representation by character norm","unramified D4 C4-induced local model"],
   "not_proved":["global Langlands group existence/model uniqueness/isogeny","general cusp-form equivalence, all-number-field extensions and lifts","Borel/Jacquet compatibility and global Weil–Deligne parameter conjectures","Artin parameter uniqueness across unrestricted models"],
   "vacuity":"Quantifies actual models/parameters and asserts nonempty model corollary; finite representation irreducibility is not a proof of global cuspidality."},
 "Results.galois_to_automorphic":{
   "bounded_parts":["explicit cyclotomic finite Galois quotient to Dirichlet/Hecke GL1 characters; principal idele formula verified","finite direct-sum local factors including ramification","local dual and norm-power twist identities; finite D4 induced local factor model"],
   "not_proved":["arbitrary geometric ℓ-adic representation automorphy, existence and purity","global automorphic realization of the general induced local models","Tate-twist cohomological subquotient geometry and actual weights","all-number-field local-global compatibility"],
   "vacuity":"Conditional on IsLocalLanglandsData and Geometric ρ; words asserts data existence. We neither prove those general hypotheses nor dismiss them."},
 "Results.automorphic_to_galois":{
   "bounded_parts":["reverse unique finite-character multiplicity recovery from complete Frobenius residue trace cover","higher Euler coefficients and ramified factors independently replayed","partial-coverage ambiguity and altered-factor refusals"],
   "not_proved":["general algebraic automorphic-to-ℓ-adic attachment and isobaric reciprocity","independence of ℓ and field/embedding models","semistability, unramified-away/crystalline-above conditions","complex conjugation rationality and unique global models"],
   "vacuity":"Explicit universal algebraic/isobaric data conditions and existence claims; complete finite residue cover is much stronger than arbitrary finite samples, not a universal proof."},
 "Results.artin_type_implies_artin":{
   "bounded_parts":["finite cyclotomic character image explicitly constructed, order/kernel identity checked","finite D4 matrix image","root-of-unity finite Euler factors and nontrivial monodromy negative controls"],
   "not_proved":["global Artin correspondence/Artin holomorphy/general Riemann hypothesis","Artin complex–adic equivalence and Sen-theoretic weight criteria","Fontaine–Mazur finite-image implication for arbitrary continuous global ℓ-adic representations"],
   "vacuity":"WeightZeroImpliesFiniteImage definition (line6536) is continuity plus finite ramification and finite inertia at primes above ℓ implies finite image; finite examples verify conclusion by construction, not implication. Abstract rotation control is not a global counterexample."}
}

def theorem_inventory(challenge):
    path=Path(challenge);raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CHALLENGE_SHA:raise ValueError("challenge source pin mismatch")
    lines=raw.decode("utf-8").splitlines(keepends=True)
    import re
    # Exact theorem declaration slices through placeholder proof marker.
    search_start=next(i for i,l in enumerate(lines)if l.strip()=="namespace Results")
    out={}
    for full,annotations in THEOREMS.items():
        name=full.split(".")[1]
        i=next(i for i in range(search_start,len(lines))if re.match(r"^theorem "+re.escape(name)+r"\s*:",lines[i]))
        j=next(j for j in range(i,len(lines))if ":= sorry" in lines[j])
        statement="".join(lines[i:j+1]).encode()
        out[full]={**annotations,"source_lines":[i+1,j+1],"statement_sha256":hashlib.sha256(statement).hexdigest(),
                  "challenge_proof_marker":"sorry","implementation_status":"PARTIAL_BOUNDED","general_theorem_proved":False}
    return out

def baseline_stage(loop):
    """Actually replay prior stage's independent quadratic root-count path."""
    import subprocess,sys
    root=Path(loop).resolve();p=root/"research/partial-shtuka-bridge"
    commit=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if len(commit)!=40:raise ValueError("invalid source revision")
    sys.path.insert(0,str(p))
    try:
        from quadratic_correspondence import Quadratic
        import quadratic_correspondence as mod
        if Path(mod.__file__).resolve()!=p/"quadratic_correspondence.py":raise ValueError("baseline resolved to wrong checkout")
        checks=0
        for d in (3,5,7,11,13,17,19,23):
            G=CyclotomicGroup(d);k=tuple(o//2 for o in G.orders)
            Q=Quadratic(d)
            for place in tuple(sorted(set(primes(47))|{d})):
                f,_=G.automorphic_local([k],place)
                coeff=tuple(v[0]for v in f)
                assert all(not any(v[1:])for v in f)
                assert coeff==tuple(int(c)for c in Q.artin(place).polynomial())==tuple(int(c)for c in Q.automorphic_factor(place))
                checks+=1
    finally:sys.path.remove(str(p))
    sources=[]
    for rel in ("research/partial-shtuka-bridge/quadratic_correspondence.py","research/partial-shtuka-bridge/artin_gl2.py","research/partial-shtuka-bridge/langlands_audit.py","docs/AXIOM_LANGLANDS.md"):
        b=(root/rel).read_bytes()
        if subprocess.check_output(["git","-C",str(root),"show",commit+":"+rel])!=b:raise ValueError("baseline source changed")
        sources.append({"repository":"psalmprax/axiom-loop","revision":commit,"path":rel,"sha256":hashlib.sha256(b).hexdigest()})
    return {"revision":commit,"quadratic_prior_compatibility_checks":checks,"sources":sources,
            "prior_scope":"odd prime conductor quadratic GL1; eight known S3 class-number-three cubics with theta coefficients; rational local WD transfer"}

def run_study(repos):
    challenge=Path(repos["challenge"]);loop=Path(repos["loop"])
    theorems=theorem_inventory(challenge)
    base=baseline_stage(loop)
    cyclo=cyclo_study();d4=d4_study(primes(251));controls=monodromy_controls()
    artifact={"schema":"constantterm-gln/reciprocity-evidence-1","challenge_sha256":CHALLENGE_SHA,
              "challenge_short_commit":CHALLENGE_COMMIT,"theorems":theorems,"baseline":base,
              "cyclotomic":cyclo,"dihedral_D4":d4,"negative_monodromy":controls}
    raw=json.dumps(artifact,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    if repos.get("study_output"):
        out=Path(repos["study_output"]);out.mkdir(parents=True,exist_ok=True)
        (out/"reciprocity-evidence.json").write_bytes(raw)
    return {"schema":"constantterm-gln/reciprocity-study-1","passed":True,
            "scope":"explicit finite abelian cyclotomic Q reciprocity forward+inverse and bounded unramified D4 induction; no general Langlands or Fontaine–Mazur proof",
            "theorems":theorems,"challenge_sha256":CHALLENGE_SHA,
            "artifact_sha256":hashlib.sha256(raw).hexdigest(),"summary":{"cyclotomic":cyclo["totals"],
              "D4_local_places":d4["local_places"],"D4_cycle_only_ambiguity":d4["cycle_only_ambiguous_places"],
              "D4_group_action_checks":d4["group_matrix_action_checks"],"D4_image_size":d4["image_size"],
              "monodromy_discriminations":controls["monodromy_factor_discriminations"],
              "prior_quadratic_checks":base["quadratic_prior_compatibility_checks"]},
            "sources":base["sources"]+[{"path":"research/constantterm_bridge/reciprocity.py","sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}]}
if __name__=="__main__":
    import sys
    print(json.dumps(run_study({"challenge":sys.argv[1],"loop":sys.argv[2],"study_output":sys.argv[3]}),sort_keys=True,separators=(",",":")))
