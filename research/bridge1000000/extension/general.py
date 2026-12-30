"""General exact Laurent/polynomial specified and existential quartic extension."""
from fractions import Fraction as F
import json,time,sys
from pathlib import Path
from collections import Counter
import quartic as Q
add,sm,mul,sub=Q.add,Q.sm,Q.mul,Q.shift
ROOT=Path(__file__).parent
def enc(d):return [[i,F(v).numerator,F(v).denominator]for i,v in sorted(d.items())if v]
def dec(d):return {i:F(n,m)for i,n,m in d if n}
def tr(d,k):return {i+k:v for i,v in d.items()if v}
def L(a,p,n,d):return add(sm(a**n,sub(p,d)),sm(-a,d))
def solve(a,n,d):
    out={};groups={}
    if d.get(0):out[0]=F(d[0],a**n-a)
    for i,v in d.items():
        if i:
            o,j=Q.dyadic(i);groups.setdefault(o,{})[j]=v
    for o,g in groups.items():
        prev=F(0)
        for j in range(max(g)+1):
            prev=a**(n-1)*prev-F(g.get(j,0),a)
            if prev:out[o*2**j]=prev
        if prev:return None
    assert L(a,2,n,out)==d
    return out
def conj(p,m,u,v):
    """Literal coefficient chart C(eta)=eta+u*eta²+v*eta³."""
    a,b,c,d=m;up,vp=sub(p,u),sub(p,v);u2=mul(u,u);u3=mul(u2,u)
    B=add(b,sm(a*a,up));C=add(c,sm(2*a,mul(b,up)),sm(a**3,vp))
    D=add(d,mul(up,add(mul(b,b),sm(2*a,c))),sm(3*a*a,mul(vp,b)))
    return (a,add(B,sm(-a,u)),add(C,sm(-2,mul(u,B)),sm(a,add(sm(2,u2),sm(-1,v)))),
            add(D,sm(-3,mul(u,C)),mul(add(sm(5,u2),sm(-2,v)),B),sm(a,add(sm(-5,u3),sm(5,mul(u,v))))))
def init(s,B,G):
    a=2**s;h=solve(a,2,B);assert h is not None
    g=solve(a,3,add(G,sm(F(-1,a),mul(B,B))));assert g is not None
    hn={i:v for i,v in h.items()if i};gn={i:v for i,v in g.items()if i}
    assert all(v.denominator==1 for v in list(hn.values())+list(gn.values()))
    u=sm(-1,hn);v=add(mul(hn,hn),sm(-1,gn))
    _,b,c,H2=conj(2,(a,B,G,{}),u,v)
    assert set(b)=={0} and not(set(c)-{0})
    return h,g,u,v,int(b[0]),int(c.get(0,0)),H2
def lower_map(p,s,h,g):
    a=p**s;b=L(a,p,2,h);c=add(L(a,p,3,g),sm(F(1,a),mul(b,b)))
    return a,b,c,{}
def valid(p,t,base,d):
    return all(F(v).denominator==1 and v%p==0 and (base=='laurent'or e+t*(p-4)>=0)for e,v in d.items())
def solve_spec(s,B,G,delta2,t,base):
    if not valid(2,t,base,delta2):return {'status':'refused','reason':'bad specified delta2'}
    h,g,u,v,b,c,H2=init(s,B,G)
    transformed=add(delta2,H2);d0=int(transformed.get(0,0))
    nc={i:x for i,x in transformed.items()if i};r=solve(2**s,4,nc)
    if r is None:return {'status':'counterexample','reason':'dyadic orbit'}
    if any(x.denominator!=1 for x in r.values()):return {'status':'counterexample','reason':'nonintegral r'}
    if not Q.predicted(s,b,c,d0):return {'status':'counterexample','reason':'constant congruence'}
    receipts=[]
    for p in (3,5,7,11,13):
        lm=lower_map(p,s,h,g);_,bb,cc,Hp=conj(p,lm,u,v)
        a,bp,cp,dn,dd=Q.direct(s,b,c,d0,p)
        assert bb=={0:bp} and cc=={0:cp}
        delta=add({0:F(dn,dd)},L(a,p,4,r),sm(-1,Hp))
        m=lm[:3]+(delta,)
        if not valid(p,t,base,delta):
            assert p==3 and base=='polynomial'
            return {'status':'counterexample','reason':'polynomial prime3 support','witness':enc(delta)}
        m2=(2**s,B,G,delta2)
        assert Q.comp_lower(2,m2,m)==Q.comp_lower(p,m,m2)
        assert Q.comp_quartic(2,m2,m)==Q.comp_quartic(p,m,m2)
        receipts.append([p,enc(delta)])
    return {'status':'pass','reason':'exact general criterion','delta2':enc(delta2),'maps':receipts}
def solve_exists(s,B,G,t,base):
    h,g,u,v,b,c,H2=init(s,B,G);a=2**s
    if base=='laurent'or t==0:
        d0=Q.construct(s,b,c)
        if d0 is None:return {'status':'counterexample','reason':'no constant lift'}
        delta2=add({0:d0},sm(-1,H2))
    else:
        d0=0
        if not Q.predicted(s,b,c,d0):return {'status':'counterexample','reason':'forced zero constant'}
        r={}
        for i in range(1,2*t):
            ri=a**3*r.get(i//2,0)if i%2==0 else 0
            ri-=F(H2.get(i,0),a)
            if ri.denominator!=1:return {'status':'counterexample','reason':'polynomial prime2 low coefficient obstruction','witness':[i,ri.numerator,ri.denominator]}
            if ri:r[i]=ri
        delta2=add(L(a,2,4,r),sm(-1,H2))
    ret=solve_spec(s,B,G,delta2,t,base);assert ret['status']!='refused'
    return ret
def checkprior():
    old=ROOT.parents[1]/'bridge100000/extension/prior209.json'
    source=ROOT.parents[1]/'bridge10000/extension/cases.json'
    if not source.exists():print('prior source missing');return
    lower={r['id']:r['input']for r in json.loads(source.read_text())}
    rows=[];cnt=Counter()
    for r in json.loads(old.read_text())['rows']:
        if r['status']!='pass':continue
        c=lower[r['prior_id']];B=dec(c['beta2']);G=dec(r['constructed_gamma2'])
        ans=solve_exists(c['power'],B,G,c['twist'],c['base'])
        cnt[ans['reason']]+=1;rows.append({'prior_id':r['prior_id'],'input':c,**ans})
    assert len(rows)==208
    (ROOT/'prior208.json').write_text(json.dumps({'counts':cnt,'rows':rows},separators=(',',':'))+'\n')
    print(cnt)
if __name__=='__main__':checkprior()
