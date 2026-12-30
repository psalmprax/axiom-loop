"""General sixth-order sparse toric continuation, prior admitted 171 maps."""
from fractions import Fraction as F
import sys,json,time
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
PREV=ROOT.parents[1]/'bridge100000000/extension'
sys.path.insert(0,str(PREV))
import general5 as P
import sixth
G=P.G;add,sm,mul,sub=G.add,G.sm,G.mul,G.sub
for _s in (1,2):P.Q.COEFF[_s,31]=P.Q.coefficients(_s,31)
def M(*xs):
    z={0:1}
    for x in xs:z=mul(z,x)
    return z
def corr6(p,m,u,v,w,r):
    a,b,c,d,e=m;up,vp,wp,rp=map(lambda x:sub(p,x),(u,v,w,r))
    u2=M(u,u);u3=M(u2,u);u4=M(u2,u2);u5=M(u4,u)
    k2=sm(-1,u);k3=add(sm(2,u2),sm(-1,v));k4=add(sm(-5,u3),sm(5,M(u,v)),sm(-1,w))
    k5=add(sm(14,u4),sm(-21,M(u2,v)),sm(6,M(u,w)),sm(3,M(v,v)),sm(-1,r))
    k6=add(sm(-42,u5),sm(84,M(u3,v)),sm(-28,M(u2,w)),sm(-28,M(u,v,v)),sm(7,M(u,r)),sm(7,M(v,w)))
    B=add(b,sm(a*a,up));C=add(c,sm(2*a,M(b,up)),sm(a**3,vp))
    D=add(d,M(up,add(M(b,b),sm(2*a,c))),sm(3*a*a,M(b,vp)),sm(a**4,wp))
    E=add(e,M(up,add(sm(2*a,d),sm(2,M(b,c)))),M(vp,add(sm(3*a*a,c),sm(3*a,M(b,b)))),sm(4*a**3,M(wp,b)),sm(a**5,rp))
    Z=add(M(up,add(sm(2*a,e),sm(2,M(b,d)),M(c,c))),M(vp,add(sm(3*a*a,d),sm(6*a,M(b,c)),M(b,b,b))),M(wp,add(sm(4*a**3,c),sm(6*a*a,M(b,b)))),sm(5*a**4,M(rp,b)))
    return add(Z,sm(a,k6),M(B,add(sm(2,k5),sm(2,M(k2,k4)),M(k3,k3))),M(C,add(sm(3,k4),sm(6,M(k2,k3)),M(k2,k2,k2))),M(D,add(sm(4,k3),sm(6,M(k2,k2)))),sm(5,M(E,k2)))
def literal6(p,m,n):
    a,b,c,d,e,f=m;x,y,z,w,v,j=n
    yp,zp,wp,vp,jp=map(lambda x:sub(p,x),(y,z,w,v,j))
    return add(sm(x,f),M(yp,add(sm(2*a,e),sm(2,M(b,d)),M(c,c))),M(zp,add(sm(3*a*a,d),sm(6*a,M(b,c)),M(b,b,b))),M(wp,add(sm(4*a**3,c),sm(6*a*a,M(b,b)))),sm(5*a**4,M(vp,b)),sm(a**6,jp))
def valid(p,t,base,f):
    return all(F(v).denominator==1 and v%p==0 and(base=='laurent'or k+t*(p-6)>=0)for k,v in f.items())
def solve_prior(s,B,C,D,E,t,base):
    h,g,u,v,w,B0,C0,D0,r4=P.init(s,B,C,D);A=2**s
    H5=P.corr(2,(A,B,C,D),u,v,w);E2=add(E,H5);E0=int(E2.get(0,0))
    R5=G.solve(A,5,{i:x for i,x in E2.items()if i});assert R5 is not None and all(x.denominator==1 for x in R5.values())
    assert P.cond(s,B0,C0,D0,E0)
    r=sm(-1,R5)
    F0=sixth.choose(s,B0,C0,D0,E0)
    if F0 is None:return {'status':'counterexample','reason':'new constant lower mod81 obstruction','witness':[B0,C0,D0,E0]}
    J2=corr6(2,(A,B,C,D,E),u,v,w,r);R={}
    if base=='polynomial'and t:
        F0=0
        if not sixth.criterion(s,B0,C0,D0,E0,F0):return {'status':'counterexample','reason':'forced zero constant','witness':[B0,C0,D0,E0]}
        for i in range(1,4*t):
            ri=(A**5*R.get(i//2,0)if i%2==0 else 0)-F(J2.get(i,0),A)
            if ri.denominator!=1:return {'status':'counterexample','reason':'polynomial prime2 low support integral obstruction','witness':[i,ri.numerator,ri.denominator]}
            if ri:R[i]=ri
    F2=add({0:F0},G.L(A,2,6,R),sm(-1,J2));assert valid(2,t,base,F2)
    assert G.solve(A,6,{i:v for i,v in add(F2,J2).items()if i})==R
    m=(A,B,C,D,E,F2);receipts=[]
    for p in (3,5,11,31):
        l=P.low(p,s,h,g,u,v,B0,C0,D0,r4);H5p=P.corr(p,l,u,v,w)
        Ep=add({0:P.prime5(s,B0,C0,D0,E0,p)},G.L(p**s,p,5,R5),sm(-1,H5p))
        l=(*l,Ep);Jp=corr6(p,l,u,v,w,r)
        *_,n,den=sixth.direct(s,B0,C0,D0,E0,F0,p)
        Fp=add({0:F(n,den)},G.L(p**s,p,6,R),sm(-1,Jp))
        if not valid(p,t,base,Fp):
            assert p in(3,5)and base=='polynomial'
            return {'status':'counterexample','reason':f'polynomial prime{p} support','witness':G.enc(Fp)}
        assert literal6(2,m,(*l,Fp))==literal6(p,(*l,Fp),m)
        receipts.append([p,G.enc(Fp)])
    return {'status':'pass','reason':'constructed all-prime sixth lift','epsilon6_2':G.enc(F2),'maps':receipts}
def prior():
    old=json.loads((PREV/'prior201.json').read_text())
    p208=json.loads((ROOT.parents[1]/'bridge1000000/extension/prior208.json').read_text());m208={r['prior_id']:r for r in p208['rows']}
    p209=json.loads((ROOT.parents[1]/'bridge100000/extension/prior209.json').read_text());m209={r['prior_id']:r for r in p209['rows']}
    rows=[];cnt=Counter();start=time.time()
    for x in old['rows']:
        if x['status']!='pass':continue
        i=x['prior_id'];p=m208[i];c=p['input'];B=G.dec(c['beta2']);C=G.dec(m209[i]['constructed_gamma2']);D=G.dec(p['delta2']);E=G.dec(x['epsilon5_2'])
        ans=solve_prior(c['power'],B,C,D,E,c['twist'],c['base']);cnt[ans['reason']]+=1;rows.append(dict(prior_id=i,**ans))
        if len(rows)%10==0:print(len(rows),cnt,time.time()-start,flush=True)
    assert len(rows)==171
    (ROOT/'prior171.json').write_text(json.dumps(dict(counts=cnt,rows=rows),separators=(',',':'))+'\n');print(cnt)
if __name__=='__main__':prior()
