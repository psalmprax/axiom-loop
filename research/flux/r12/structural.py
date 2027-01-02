"""Finite-field Hankel realization. Structural rank is inferred, not assumed true.
Independent audit of a frozen predictor is on exactly 511 binary words.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from random import Random
from metagenesis import ExactAccess, words
from competitive import domain, max_misses

A=(0,1)
def parity(x):return x.bit_count()&1

def apply(v, rows):
    ans=0
    for i,r in enumerate(rows):
        if (v>>i)&1:ans^=r
    return ans

def invert(rows):
    n=len(rows)
    a=[x|(1<<(i+n)) for i,x in enumerate(rows)]
    for j in range(n):
        k=next((k for k in range(j,n) if (a[k]>>j)&1),None)
        if k is None:raise ValueError("singular")
        a[j],a[k]=a[k],a[j]
        for k in range(n):
            if k!=j and (a[k]>>j)&1:a[k]^=a[j]
    return tuple(x>>n for x in a)

@dataclass(frozen=True)
class Linear:
    initial:int
    matrices:tuple
    final:int
    def predict(self,w):
        v=self.initial
        for a in w:v=apply(v,self.matrices[a])
        return parity(v&self.final)

def build(access,train_budget,rank_cap=10):
    """Incremental Hankel cross; proposal generated from actual observations.

    With true global Hankel rank equal to rank(B), the reconstruction is exact.
    Without that assumption neither rank stabilization nor closure is proof.
    A known mismatch triggers basis augmentation; no audit observations used.
    """
    if type(access) is not ExactAccess or access.cache or type(train_budget) is not int or not 1<=train_budget<=access.limit:
        raise ValueError("fresh exact access/budget")
    class Stop(Exception):pass
    def obs(w):
        if w not in domain():raise Stop("out of domain")
        if w not in access.cache and access.reads>=train_budget:raise Stop("budget")
        y=access(w)
        if type(y) is not int or y not in A:raise ValueError("exact binary required")
        return y
    def row(p,S):return sum(obs(p+s)<<i for i,s in enumerate(S))
    P=[];S=[];snapshot=((),())
    model=Linear(0,((),()),0)
    # First query a visible nonzero seed. Long enough all-zero traces can
    # conceal an arbitrary later relation; do not treat them as a proof.
    try:
        witness=next((w for w in words(A,4) if obs(w)),None)
        if witness is None:return model,tuple(P),tuple(S),"zero proposal"
        P.append(());S.append(witness)
        while len(P)<=rank_cap:
            B=tuple(row(p,S) for p in P);inv=invert(B)
            initial=apply(row((),S),inv)
            T=tuple(tuple(apply(row(p+(a,),S),inv) for p in P) for a in A)
            final=sum(obs(p)<<j for j,p in enumerate(P))
            model=Linear(initial,T,final)
            snapshot=(tuple(P),tuple(S))
            # Known counterexample yields a rank-increasing Hankel entry
            # through a telescoping relation along its prefixes.
            mismatch=next((w for w,y in access.cache.items() if model.predict(w)!=y),None)
            if mismatch is not None:
                candidates=[(mismatch[:i],mismatch[i:]) for i in range(len(mismatch)+1)]
            else:candidates=[]
            # Basis closure under extending rows and prepending columns.
            rows=list(dict.fromkeys([()]+[p+(a,) for p in P for a in A]))
            cols=list(dict.fromkeys([()]+[(a,)+s for s in S for a in A]))
            candidates+=sorted(product(rows,cols),key=lambda ps:(len(ps[0])+len(ps[1]),ps))
            added=False
            for p,s in candidates:
                if p in P or s in S or p+s not in domain():continue
                try:
                    coeff=apply(row(p,S),inv)
                    col=sum(obs(q+s)<<j for j,q in enumerate(P))
                    if obs(p+s)!=parity(coeff&col):
                        P.append(p);S.append(s);added=True;break
                except Stop:
                    # Do not discard a proposal solely because a new row/col
                    # exceeds the finite domain or total budget.
                    if access.reads>=train_budget:raise
                    continue
            if not added:
                if mismatch is not None:return model,tuple(P),tuple(S),"unresolved training witness"
                # A finite local closure can conceal high-rank delayed modes.
                # Reserve a deterministic diverse context sweep; all these
                # measurements are training data, never the statistical audit.
                probes=list(dict.fromkeys([(a,)*n for n in range(2,9) for a in A]+[tuple((a+j)%2 for j in range(n)) for n in range(2,9) for a in A]))
                escaped=False
                for w in probes:
                    if w not in access.cache and obs(w)!=model.predict(w):
                        escaped=True;break
                if escaped:continue
                return model,tuple(P),tuple(S),"closure plus context sweep"
            if len(P)>rank_cap:break
    except Stop:
        pass
    return model,*snapshot,"budget or rank cap"

def structural(access,rng,train_budget=18,audit_budget=55):
    if type(audit_budget) is not int or audit_budget<1 or train_budget+audit_budget>access.limit:raise ValueError("budget")
    model,P,S,reason=build(access,train_budget)
    training=tuple(access.cache.items())
    errors=sum(model.predict(w)!=y for w,y in training)
    if errors:return dict(status="REFUSE_TRAIN",model=None,rank=len(model.matrices[0]),reads=access.reads,reason=reason,upper=None,training=training,audit=(),P=P,S=S)
    unknown=[w for w in domain() if w not in access.cache]
    audit=tuple((w,access(w)) for w in rng.sample(unknown,min(audit_budget,len(unknown))))
    if any(type(y) is not int or y not in A for _,y in audit):raise ValueError("exact binary required")
    mismatch=sum(model.predict(w)!=y for w,y in audit)
    upper=None if mismatch else max_misses(len(unknown),len(audit))
    return dict(status="REFUSE_AUDIT" if mismatch else "FINITE_RISK_BOUND",model=None if mismatch else model,rank=len(model.matrices[0]),reads=access.reads,reason=reason,upper=upper,training=training,audit=audit,P=P,S=S)
def independent_verify(receipt):
    """Independent check of all stored outcomes, exact probability, and rank."""
    from math import comb
    try:
        if receipt["status"]!="FINITE_RISK_BOUND":return False
        m=receipt["model"];t=receipt["training"];a=receipt["audit"];n=len(domain())-len(t);k=len(a)
        if not isinstance(m,Linear) or not k or len({w for w,_ in t+a})!=len(t+a):return False
        if any(w not in domain() or type(y) is not int or y not in A or m.predict(w)!=y for w,y in t+a):return False
        r=len(m.matrices[0])
        if receipt["rank"]!=r or len(m.matrices)!=2 or len(m.matrices[1])!=r:return False
        if any(type(v) is not int or not 0<=v<1<<r for v in (m.initial,m.final,*m.matrices[0],*m.matrices[1])):return False
        P,S=receipt["P"],receipt["S"]
        if len(P)!=r or len(S)!=r or len(set(P))!=r or len(set(S))!=r:return False
        data=dict(t)
        if r:
            B=tuple(sum(data[p+s]<<j for j,s in enumerate(S)) for p in P)
            # Verify invertibility by independent elimination of columns.
            vectors=list(B)
            pivot=0
            for j in range(r):
                i=next((i for i in range(pivot,r) if (vectors[i]>>j)&1),None)
                if i is None:continue
                vectors[pivot],vectors[i]=vectors[i],vectors[pivot]
                for i in range(pivot+1,r):
                    if (vectors[i]>>j)&1:vectors[i]^=vectors[pivot]
                pivot+=1
            if pivot!=r:return False
            for j,s in enumerate(S):
                if parity(m.initial & sum(((B[i]>>j)&1)<<i for i in range(r)))!=data[s]:return False
            for i,p in enumerate(P):
                if (m.final>>i)&1!=data[p]:return False
                for symbol in A:
                    for j,s in enumerate(S):
                        if parity(m.matrices[symbol][i] & sum(((B[col]>>j)&1)<<col for col in range(r)))!=data[p+(symbol,)+s]:return False
        u=receipt["upper"]
        return type(u) is int and 0<=u<=n-k and 20*comb(n-u,k)>=comb(n,k) and (u==n-k or 20*comb(n-u-1,k)<comb(n,k)) and receipt["reads"]==len(t)+len(a)
    except (TypeError,KeyError,AttributeError,IndexError,ValueError):return False

def risk_admitted(r):
    return independent_verify(r) and Fraction(r["upper"],len(domain()))<=Fraction(1,20)
