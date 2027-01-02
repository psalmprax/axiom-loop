"""AXIOM-METAGENESIS R11: a finite-domain competition and holdout certificate.

Not a theorem of arbitrary device identification. Each observation is exact;
randomized coverage is conditional on a fixed truth and an independent uniform
audit drawn after the prediction table is frozen.
"""
from functools import lru_cache
from itertools import product
from math import comb
from random import Random
from fractions import Fraction
from metagenesis import Moore, ExactAccess, words
from metagenesis_version_space import family, canonical, conditional_discovery

A=(0,1)
H=8

def count_model(weights, modulus, hit):
    return canonical(tuple(int(s in hit) for s in range(modulus)),
                     tuple(tuple((s+d)%modulus for d in weights) for s in range(modulus)))

def delay_model(pattern):
    """Output one after first occurrence of pattern; standard prefix automaton."""
    n=len(pattern)
    tr=[]
    for s in range(n):
        row=[]
        for a in A:
            q=pattern[:s]+(a,)
            row.append(max(j for j in range(min(n,len(q))+1) if j==0 or q[-j:]==pattern[:j]))
        tr.append(tuple(row))
    return canonical((0,)*n+(1,),tuple(tr)+((n,n),))

@lru_cache(maxsize=1)
def universe():
    # Separate families, then remove duplicate complete finite-domain signatures.
    catalog={}
    def add(model, label):
        sig=tuple(model.predict(w) for w in words(A,H))
        if sig not in catalog:catalog[sig]=(model,label)
    for m in family():add(m,"moore3")
    for n in range(4,10):
        for weight in ((1,0),(0,1),(1,1),(1,2),(2,1)):
            for residue in range(n):add(count_model(weight,n,{residue}),"modular")
        for a in A:
            add(delay_model((a,)*n),"delayed")
    for n in range(3,7):
        for p in product(A,repeat=n): add(delay_model(p),"substring")
    return tuple((m,label,sig) for sig,(m,label) in catalog.items())

@lru_cache(maxsize=1)
def domain():return tuple(words(A,H))

@lru_cache(maxsize=1)
def masks():
    out=[]
    for i,w in enumerate(domain()):
        mask=sum(1<<j for j,(_,_,sig) in enumerate(universe()) if sig[i])
        out.append((w,mask))
    return tuple(out)

def max_misses(n,k,alpha=Fraction(1,20)):
    """Largest non-rejected number of adversarial errors when k draws all agree."""
    if type(n) is not int or type(k) is not int or not 0<=k<=n or not 0<alpha<1:
        raise ValueError("invalid audit parameters")
    denominator=comb(n,k)
    lo,hi=0,n
    while lo<hi:
        mid=(lo+hi+1)//2
        if n-mid>=k and comb(n-mid,k)*alpha.denominator>=denominator*alpha.numerator:lo=mid
        else:hi=mid-1
    return lo

def compete(access, audit_rng, train_budget=18, audit_budget=14, cost_aware=True):
    """Plan with pair split/cost, freeze winner, independently audit.

    If all supplied candidates are contradicted refuse. A finite audit bound
    refers ONLY to the explicit H<=8 domain, independent of candidate family.
    A mismatched audit refuses rather than revising on the same audit.
    """
    if type(access) is not ExactAccess or access.cache:
        raise ValueError("fresh exact access required; shot data need separate confidence accounting")
    if type(train_budget) is not int or type(audit_budget) is not int or min(train_budget,audit_budget)<1 or train_budget+audit_budget>access.limit:
        raise ValueError("invalid disjoint query budgets")
    pool=(1<<len(universe()))-1
    trace=[]
    for _ in range(train_budget):
        candidates=[]
        for w,mask in masks():
            if w in access.cache: continue
            one=(pool&mask).bit_count();zero=pool.bit_count()-one
            if min(one,zero)==0:continue
            # Integer rational score; pair discrimination per reset + action cost.
            gain=Fraction(one*zero,4+len(w) if cost_aware else 1)
            candidates.append((-gain,len(w),w,mask))
        if not candidates:break
        _,_,w,mask=min(candidates)
        y=access(w)
        if type(y) is not int or y not in A:raise ValueError("exact binary observations required")
        trace.append((w,y));pool=pool&mask if y else pool&~mask
        if not pool:break
    if not pool:return dict(status="REFUTE",train=trace,audit=[],model=None,upper=None,remaining=0)
    members=[i for i in range(len(universe())) if (pool>>i)&1]
    idx=min(members,key=lambda i:(len(universe()[i][0].outputs),i))
    model,label,sig=universe()[idx]
    # At freeze all training observations must match the selected table.
    unknown=[w for w in domain() if w not in access.cache]
    chosen=audit_rng.sample(unknown,min(audit_budget,len(unknown)))
    aud=[]
    for w in chosen:
        y=access(w)
        if type(y) is not int or y not in A:raise ValueError("exact binary observations required")
        aud.append((w,y))
    mismatch=sum(model.predict(w)!=y for w,y in aud)
    upper=None if mismatch else max_misses(len(unknown),len(aud))
    return dict(status="REFUTE_AUDIT" if mismatch else "FINITE_RISK_BOUND",
                train=trace,audit=aud,model=None if mismatch else model,
                candidate=idx,label=label,upper=upper,remaining=len(members),
                unknown_before_audit=len(unknown),mismatches=mismatch, domain_size=len(domain()), confidence_numerator=19, confidence_denominator=20)

def verify(receipt):
    """Independent arithmetic path: check transcript, sample uniqueness, bound.
    Does not prove randomness or physical provenance. Exact observations assumed.
    """
    try:
        index=receipt["candidate"]
        if type(index) is not int or not 0<=index<len(universe()):return False
        m=universe()[index][0];t=receipt["train"];a=receipt["audit"]
        if receipt["status"]!="FINITE_RISK_BOUND" or not a:return False
        if receipt["model"]!=m:return False
        seen=set()
        for w,y in t+a:
            if w in seen or w not in domain() or type(y) is not int or y not in A or m.predict(w)!=y:return False
            seen.add(w)
        n=len(domain())-len(t);k=len(a)
        if n!=receipt["unknown_before_audit"]:return False
        u=receipt["upper"]
        if type(u) is not int or not 0<=u<=n-k:return False
        den=comb(n,k)
        if 20*comb(n-u,k)<den:return False
        if u<n-k and 20*comb(n-u-1,k)>=den:return False
        if receipt["mismatches"]!=0 or receipt["domain_size"]!=len(domain()) or receipt["confidence_numerator"]!=19 or receipt["confidence_denominator"]!=20:return False
        remaining=sum(all(x.predict(w)==y for w,y in t) for x,_,_ in universe())
        return remaining==receipt["remaining"]
    except (ValueError,TypeError,KeyError,IndexError):return False

def required_audit(n, maximum_misses):
    """Minimum independent audit size needed for the requested upper bound."""
    if type(n) is not int or type(maximum_misses) is not int or not 0<=maximum_misses<=n:
        raise ValueError("invalid target")
    lo,hi=0,n
    while lo<hi:
        mid=(lo+hi)//2
        if max_misses(n,mid)<=maximum_misses:hi=mid
        else:lo=mid+1
    return lo

def authorize_risk(receipt, target=Fraction(1,20)):
    """Do not promote a finite bound that misses the caller's risk target."""
    if not isinstance(target,Fraction) or not 0<=target<=1:
        raise ValueError("exact rational target required")
    return verify(receipt) and Fraction(receipt["upper"],receipt["domain_size"])<=target
