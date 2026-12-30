"""Third-order multiplicative-coordinate λ-character criterion, integer Laurent inputs."""
from math import isqrt
from collections import Counter
import json

def b2(c):return c*(c-1)//2
def b3(c):return c*(c-1)*(c-2)//6
def inp(roots,coeff,rank=None,kind='poly'):
    roots=sorted(roots);return {'roots':roots,'coeff':[[u,*v] for u,v in sorted(coeff.items()) if any(v)],
                               'rank':len(roots) if rank is None else rank,'kind':kind}
def unpack(c):
    return dict((u,(a,b,d)) for u,a,b,d in c['coeff'])
def classify(c):
    roots=c['roots'];n=c['rank'];m=Counter(roots);coeff=unpack(c)
    if len(roots)>n:return False,'rank overflow'
    for u,(a,b,d) in coeff.items():
        r=m[u]
        if r==0:return False,'unrepresented monomial'
        if r==1 and b!=b2(a):return False,'second-order pole'
        if r==1 and d!=b3(a):return False,'third-order pole rank1'
        if r==2 and 2*d!=(a-2)*b-b3(a):return False,'third-order pole rank2'
    if c['kind']!='poly' and n!=len(roots):return False,'nonunit determinant'
    if c['kind']=='su' and (sum(roots) or sum(a for a,_,_ in coeff.values())):return False,'determinant not one'
    return True,'admitted'
def mul4(a,b):
    return (a[0]*b[0],a[0]*b[1]+a[1]*b[0],a[0]*b[2]+a[1]*b[1]+a[2]*b[0],
            a[0]*b[3]+a[1]*b[2]+a[2]*b[1]+a[3]*b[0])
def add4(a,b):return tuple(x+y for x,y in zip(a,b))
def ring(c):
    m=Counter(c['roots']);coeff=unpack(c)
    return {u:(m[u],*coeff.get(u,(0,0,0))) for u in m.keys()|coeff.keys()}
def tensor(a,b):
    h={}
    for u,x in ring(a).items():
        for v,y in ring(b).items():
            w=u+v;h[w]=add4(h.get(w,(0,0,0,0)),mul4(x,y))
    roots=[u+v for u in a['roots'] for v in b['roots']]
    kind='su' if a['kind']==b['kind']=='su' else 'gl' if a['kind']!='poly' and b['kind']!='poly' else 'poly'
    return inp(roots,{u:x[1:] for u,x in h.items()},a['rank']*b['rank'],kind)
def notes(c):
    m=Counter(c['roots']);obs=[];nonsplit=[]
    for u,(a,b,d) in unpack(c).items():
        r=m[u]
        if r==2:
            rhs=(a-2)*b-b3(a)
            if rhs%2:obs.append([u,rhs])  # forced e=rhs/2 outside Z
            if 2*d==rhs:
                ab=b2(a)-b;disc=a*a-4*ab
                if disc<0 or isqrt(disc)**2!=disc:nonsplit.append([u,disc])
    return obs,nonsplit
