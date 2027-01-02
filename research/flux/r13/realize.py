"""Active complex Hankel realization; bounded validation, no hidden-rank claim."""
from field import *
from itertools import product
from dataclasses import dataclass
from random import Random
from math import comb

def words(alpha,h):
    for n in range(h+1):yield from product(range(alpha),repeat=n)

@dataclass(frozen=True)
class Model:
    initial:tuple
    matrices:tuple
    final:tuple
    def predict(self,w):
        if not self.initial:return ZERO
        v=self.initial
        for a in w:v=matvec(v,self.matrices[a])
        return dot(v,self.final)
    @property
    def rank(self):return len(self.initial)
class Limit(Exception):pass
class Access:
    def __init__(self,oracle,limit):
        self.oracle=oracle;self.limit=limit;self.cache={};self.steps=0
    def __call__(self,w):
        if w not in self.cache:
            if len(self.cache)>=self.limit:raise Limit
            x=self.oracle(w)
            if not isinstance(x,K):raise ValueError("exact phase-referenced field observation required")
            self.cache[w]=x;self.steps+=len(w)
        return self.cache[w]

def fit(access,alpha=2,h=7,budget=180,rank_cap=16):
    if access.cache or budget>access.limit or min(alpha,h,budget,rank_cap)<1:raise ValueError("fresh access")
    D=set(words(alpha,h));P=[];S=[];snapshot=((),())
    model=Model((),tuple(() for _ in range(alpha)),())
    def obs(w):
        if w not in D or w not in access.cache and len(access.cache)>=budget:raise Limit
        return access(w)
    def row(p,S):return tuple(obs(p+s) for s in S)
    try:
        witness=next((w for w in words(alpha,min(h,4)) if obs(w)),None)
        if witness is None:return model,tuple(P),tuple(S)
        P.append(());S.append(witness)
        while len(P)<=rank_cap:
            B=tuple(row(p,S) for p in P);inv=invert(B)
            ini=matvec(row((),S),inv)
            mats=tuple(tuple(matvec(row(p+(a,),S),inv) for p in P) for a in range(alpha))
            fin=tuple(obs(p) for p in P)
            model=Model(ini,mats,fin);snapshot=(tuple(P),tuple(S))
            mismatch=next((w for w,y in access.cache.items() if model.predict(w)!=y),None)
            candidates=[] if mismatch is None else [(mismatch[:i],mismatch[i:]) for i in range(len(mismatch)+1)]
            rr=list(dict.fromkeys([()]+[p+(a,) for p in P for a in range(alpha)]))
            ss=list(dict.fromkeys([()]+[(a,)+s for s in S for a in range(alpha)]))
            candidates+=sorted(product(rr,ss),key=lambda ps:(len(ps[0])+len(ps[1]),ps))
            added=False
            for p,s in candidates:
                if p in P or s in S or p+s not in D:continue
                try:
                    coeff=matvec(row(p,S),inv);col=tuple(obs(q+s) for q in P)
                    if obs(p+s)!=dot(coeff,col):
                        P.append(p);S.append(s);added=True;break
                except Limit:
                    if len(access.cache)>=budget:raise
            if added:continue
            if mismatch is not None:break
            probes=list(dict.fromkeys([(a,)*n for n in range(2,h+1) for a in range(alpha)]+[tuple((a+j)%alpha for j in range(n)) for n in range(2,h+1) for a in range(alpha)]))
            escaped=False
            for w in probes:
                if w not in access.cache and obs(w)!=model.predict(w):escaped=True;break
            if not escaped:break
    except Limit:pass
    return model,*snapshot

def upper(n,k):
    lo,hi=0,n
    while lo<hi:
        m=(lo+hi+1)//2
        if n-m>=k and 20*comb(n-m,k)>=comb(n,k):lo=m
        else:hi=m-1
    return lo

def learn(access,rng,alpha,h,train,audit):
    if train+audit>access.limit or audit<1:raise ValueError("budget")
    m,P,S=fit(access,alpha,h,train);t=tuple(access.cache.items())
    if any(m.predict(w)!=y for w,y in t):return dict(status="REFUSE_TRAIN",model=None,P=P,S=S,training=t,audit=(),bound=None,rank=m.rank)
    D=tuple(words(alpha,h));unseen=[w for w in D if w not in access.cache]
    a=tuple((w,access(w)) for w in rng.sample(unseen,min(audit,len(unseen))))
    mismatch=any(m.predict(w)!=y for w,y in a)
    return dict(status="REFUSE_AUDIT" if mismatch else "FINITE_BOUND",model=None if mismatch else m,P=P,S=S,training=t,audit=a,bound=None if mismatch else upper(len(unseen),len(a)),rank=m.rank)

def verify(r,alpha,h):
    # Independently check all observed equations and size/eligibility arithmetic.
    try:
        if r["status"]!="FINITE_BOUND":return False
        m=r["model"];P,S=r["P"],r["S"];t,a=r["training"],r["audit"];d=m.rank
        D=set(words(alpha,h));n=len(D)-len(t);k=len(a)
        if d!=r["rank"] or len(P)!=d or len(S)!=d or len(set(P))!=d or len(set(S))!=d or len(m.final)!=d or len(m.matrices)!=alpha or any(len(M)!=d or any(len(v)!=d for v in M) for M in m.matrices):return False
        if not k or len({w for w,_ in t+a})!=len(t+a) or any(w not in D or any(type(v) is not int for v in w) or not isinstance(y,K) or m.predict(w)!=y for w,y in t+a):return False
        if d:
            data=dict(t);B=tuple(tuple(data[p+s] for s in S) for p in P)
            # Verify rank via independently triangularized elimination.
            rows=[list(v) for v in B]
            for j in range(d):
                p=next((p for p in range(j,d) if rows[p][j]),None)
                if p is None:return False
                rows[p],rows[j]=rows[j],rows[p]
                for i in range(j+1,d):
                    if rows[i][j]:
                        x=rows[i][j]/rows[j][j];rows[i]=[a-x*b for a,b in zip(rows[i],rows[j],strict=True)]
            if matvec(m.initial,B)!=tuple(data[s] for s in S) or m.final!=tuple(data[p] for p in P):return False
            for a0,M in enumerate(m.matrices):
                if matrix_mul(M,B)!=tuple(tuple(data[p+(a0,)+s] for s in S) for p in P):return False
        u=r["bound"]
        return type(u) is int and 0<=u<=n-k and 20*comb(n-u,k)>=comb(n,k) and (u==n-k or 20*comb(n-u-1,k)<comb(n,k))
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,ZeroDivisionError):return False
