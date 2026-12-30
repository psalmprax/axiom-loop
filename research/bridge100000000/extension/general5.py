"""General fifth-order extension of the admitted sparse toric family.
Requires the preceding bridge1000000/extension artifacts (same workspace).
"""
from fractions import Fraction as F
import sys,json,time
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
PREV=ROOT.parents[1]/'bridge1000000/extension'
sys.path.insert(0,str(PREV))
import general as G
import quartic as Q
add,sm,mul,sub=G.add,G.sm,G.mul,G.sub
def cond(s,B,C,D,E):
    if s==1:return (E+C*C)%3==0 and (3*B**4+3*B*B*C+C*C+2*E-3)%5==0
    return (25*B*C+12*D)%27==0 and ((B*B+C)**2-1)%5==0 and (E+B*B*C+11*B*D+6*C*C)%17==0
def choose(s,B,C,D):
    if s==2 and ((25*B*C+12*D)%27 or ((B*B+C)**2-1)%5):return None
    return next(e for e in range(0,510,2)if cond(s,B,C,D,e))
def prime5(s,B,C,D,E,p):
    a,b,c,n,den=Q.direct(s,B,C,D,p);d=F(n,den);A=2**s
    assert d.denominator==1
    en=(a**5-a)*E+B*(2*a*d+2*b*c)+C*(3*a*a*c+3*a*b*b)+4*D*a**3*b-b*(2*A*D+2*B*C)-c*(3*A*A*C+3*A*B*B)-4*d*A**3*B
    return F(en,A**5-A)
def init(s,B,C,D):
    h,g,u,v,B0,C0,H2=G.init(s,B,C)
    dt=add(D,H2);D0=int(dt.get(0,0));r=G.solve(2**s,4,{i:x for i,x in dt.items()if i})
    assert r is not None and all(x.denominator==1 for x in r.values())and Q.predicted(s,B0,C0,D0)
    w=sm(-1,r)
    return h,g,u,v,w,B0,C0,D0,r
def corr(p,m,u,v,w):
    # Fifth coefficient of K_p o m o K^-1, with input fifth coefficient0.
    # K=eta+u eta²+v eta³+w eta⁴.
    a,b,c,d=m;up,vp,wp=sub(p,u),sub(p,v),sub(p,w)
    u2=mul(u,u);u3=mul(u2,u);u4=mul(u2,u2);k2=sm(-1,u);k3=add(sm(2,u2),sm(-1,v))
    k4=add(sm(-5,u3),sm(5,mul(u,v)),sm(-1,w))
    k5=add(sm(14,u4),sm(-21,mul(u2,v)),sm(6,mul(u,w)),sm(3,mul(v,v)))
    B=add(b,sm(a*a,up));C=add(c,sm(2*a,mul(b,up)),sm(a**3,vp))
    D=add(d,mul(up,add(mul(b,b),sm(2*a,c))),sm(3*a*a,mul(b,vp)),sm(a**4,wp))
    E=add(mul(up,add(sm(2*a,d),sm(2,mul(b,c)))),mul(vp,add(sm(3*a*a,c),sm(3*a,mul(b,b)))),sm(4*a**3,mul(wp,b)))
    return add(E,sm(a,k5),mul(B,add(sm(2,k4),sm(2,mul(k2,k3)))),mul(C,add(sm(3,k3),sm(3,mul(k2,k2)))),sm(4,mul(D,k2)))
def low(p,s,h,g,u,v,B0,C0,D0,r):
    m=G.lower_map(p,s,h,g);a=m[0];_,_,_,Hp=G.conj(p,m,u,v)
    _,_,_,n,den=Q.direct(s,B0,C0,D0,p)
    return (*m[:3],add({0:F(n,den)},G.L(a,p,4,r),sm(-1,Hp)))
def valid(p,t,base,e):
    return all(F(v).denominator==1 and (base=='laurent'or k+t*(p-5)>=0)and v%p==(1 if p==5 and k==0 else 0)for k,v in e.items()) and (p!=5 or e.get(0,0)%5==1)
def literal5(p,m,n):
    a,b,c,d,e=m;x,y,z,w,v=n
    yp,zp,wp,vp=sub(p,y),sub(p,z),sub(p,w),sub(p,v)
    return add(sm(x,e),mul(yp,add(sm(2*a,d),sm(2,mul(b,c)))),mul(zp,add(sm(3*a*a,c),sm(3*a,mul(b,b)))),sm(4*a**3,mul(wp,b)),sm(a**5,vp))
def exists(s,B,C,D,t,base):
    h,g,u,v,w,B0,C0,D0,r=init(s,B,C,D);A=2**s
    E0=choose(s,B0,C0,D0)
    if E0 is None:return {'status':'counterexample','reason':'constant new lower obstruction','witness':[B0,C0,D0]}
    H2=corr(2,(A,B,C,D),u,v,w)
    R={}
    if base=='polynomial'and t:
        E0=0
        if not cond(s,B0,C0,D0,E0):return {'status':'counterexample','reason':'forced zero constant','witness':[B0,C0,D0]}
        for i in range(1,3*t):
            ri=(A**4*R.get(i//2,0)if i%2==0 else 0)-F(H2.get(i,0),A)
            if ri.denominator!=1:return {'status':'counterexample','reason':'polynomial prime2 low support integral obstruction','witness':[i,ri.numerator,ri.denominator]}
            if ri:R[i]=ri
    E2=add({0:E0},G.L(A,2,5,R),sm(-1,H2))
    assert valid(2,t,base,E2)
    assert G.solve(A,5,{i:v for i,v in add(E2,H2).items()if i})==R
    m=(A,B,C,D,E2);receipts=[]
    for p in (3,5,7,11,13,17):
        l=low(p,s,h,g,u,v,B0,C0,D0,r);Hp=corr(p,l,u,v,w)
        Ep=add({0:prime5(s,B0,C0,D0,E0,p)},G.L(p**s,p,5,R),sm(-1,Hp))
        if not valid(p,t,base,Ep):
            assert p==3 and base=='polynomial'
            return {'status':'counterexample','reason':'polynomial prime3 support','witness':G.enc(Ep)}
        assert literal5(2,m,(*l,Ep))==literal5(p,(*l,Ep),m)
        receipts.append([p,G.enc(Ep)])
    return {'status':'pass','reason':'constructed all-prime quintic','epsilon5_2':G.enc(E2),'maps':receipts}
def prior():
    old=json.loads((PREV/'prior208.json').read_text());prev=json.loads((ROOT.parents[1]/'bridge100000/extension/prior209.json').read_text());prevmap={r['prior_id']:r for r in prev['rows']}
    counts=Counter();rows=[]
    for row in old['rows']:
        if row['status']!='pass':continue
        c=row['input'];p=row['prior_id'];B=G.dec(c['beta2']);C=G.dec(prevmap[p]['constructed_gamma2']);D=G.dec(row['delta2'])
        ans=exists(c['power'],B,C,D,c['twist'],c['base']);counts[ans['reason']]+=1
        rows.append(dict(prior_id=p,**ans))
        if len(rows)%20==0:print(len(rows),counts,flush=True)
    assert len(rows)==201
    (ROOT/'prior201.json').write_text(json.dumps(dict(counts=counts,rows=rows),separators=(',',':'))+'\n')
    print(counts)
if __name__=='__main__':prior()
