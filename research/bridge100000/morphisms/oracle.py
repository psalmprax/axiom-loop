"""Independent Newton recurrence. No pole identities or criterion imported."""
from collections import Counter
from math import comb
from hashlib import sha256
import json

ZERO=(0,0,0,0)
def validate(c):
    # Literal power-sum computation via truncated binomial substitutions.
    r=len(c['roots']);n=c['rank'];base=Counter(c['roots']);data={u:(a,b,d) for u,a,b,d in c['coeff']}
    B={u:(base[u],*data.get(u,(0,0,0))) for u in base.keys()|data.keys()}
    # A common denominator has degree <=3 per nonzero tangent support.
    # After multiplication by it, numerator degree <=r+q. Checking n+1..max(r,n)+q suffices.
    q=3*len(data);L=max(r,n)+q;L=max(L,n+1)
    E=[{0:(1,0,0,0)}];P=[None];cnt=0
    for k in range(1,L+1):
        a=k;b=k*(k-1)//2;d=k*(k-1)*(k-2)//6;S={}
        for u,(f,g,h,i) in B.items():
            t=(f,a*g,b*g+a*a*h,d*g+2*a*b*h+a*a*a*i)
            if any(t):S[k*u]=t
        P.append(S);z={}
        for j in range(1,k+1):
            sign=1 if j&1 else -1
            for u,(x0,x1,x2,x3) in E[k-j].items():
                for v,(y0,y1,y2,y3) in P[j].items():
                    t=z.get(u+v)
                    if t is None:t=[0,0,0,0];z[u+v]=t
                    t[0]+=sign*x0*y0
                    t[1]+=sign*(x0*y1+x1*y0)
                    t[2]+=sign*(x0*y2+x1*y1+x2*y0)
                    t[3]+=sign*(x0*y3+x1*y2+x2*y1+x3*y0)
        A={}
        for u,t in z.items():
            if any(x%k for x in t):return False,'nonintegral Newton coefficient',[k,u,t,k],cnt
            a=tuple(x//k for x in t)
            if any(a):A[u]=a
        E.append(A);cnt+=len(A)
        if k>n and A:
            u=min(A);return False,'nonzero exterior coefficient above rank',[k,u,list(A[u])],cnt
    det=E[n]
    if c['kind']!='poly':
        plain={u:v[0] for u,v in det.items() if v[0]}
        if len(plain)!=1 or next(iter(plain.values()))!=1:return False,'nonunit determinant',[n,sorted(det.items())],cnt
        if c['kind']=='su' and det!={0:(1,0,0,0)}:return False,'determinant not one',[n,sorted(det.items())],cnt
    digest=sha256(json.dumps([sorted(p.items()) for p in E[:n+1]],separators=(',',':')).encode()).hexdigest()
    return True,'Newton polynomial and determinant',digest,cnt
