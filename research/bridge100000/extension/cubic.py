"""Complete scoped epsilon^4 lift classifier + 16,000 distinct actual inputs."""
import json,random,time,math,sys
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import base_higher as H
ROOT=Path(__file__).parent
add,scale,prod,shift,sub,encode,decode=H.add,H.scale,H.prod,H.shift,H.sub,H.encode,H.decode
def K(a,p,g):return add(scale(sub(g,p),a**3),scale(g,-a))
def E(a,R):
    z={}
    for e,v in R.items():
        if e:
            o,i=H.oddpart(e);z[o]=z.get(o,0)+v/F(a**(2*i))
    return {o:v for o,v in z.items()if v}
def solveK(a,R):
    # Independent coefficient recurrence for K=a³ sigma2−a.
    assert a>1;out={}
    if R.get(0):out[0]=R[0]/F(a*(a*a-1))
    groups={}
    for e,v in R.items():
        if e:
            o,i=H.oddpart(e);groups.setdefault(o,{})[i]=v
    for o,seq in groups.items():
        z=F(0)
        for i in range(max(seq)+1):
            z=a*a*z-seq.get(i,0)/F(a)
            if z:out[o*(1<<i)]=z
        if z:return None
    assert K(a,2,out)==R
    return out
def P(a,b):return scale(prod(b,b),F(1,a))
def gamma(p,s,h,g):
    a=p**s;return add(K(a,p,g),P(a,H.L(a,p,h)))
def construct(c,h,B):
    s=c['power'];A=2**s;t=c['twist'];b=B[0];base=c['base']
    if s==4:
        r=H.cubic_receipt(c,h,B);assert r['obstruction']
        return None,dict(reason='s4 constant prime3 obstruction',witness=r)
    if s==2 and b%3==0:
        return None,dict(reason='s2 constant prime3 obstruction',witness=[int(b),3])
    if base=='polynomial' and t>0 and s==1 and b%3==0:
        return None,dict(reason='s1 positive twist forces wrong prime3 constant',witness=[int(b),t])
    # choose even gamma2 constant, zero whenever polynomial twist positive
    Q=P(A,B)
    z=0 if s==2 or(base=='polynomial'and t>0)else next(x for x in (0,2,4)if (4*(x-Q[0])+P(3,H.L(3,3,h)).get(0,F(0)))%3==1);g={0:(F(z)-Q[0])/F(A*(A*A-1))}
    if base=='polynomial'and t>0:
        for n in range(1,t):
            f=Q.get(n,F(0))/A
            if f.denominator!=1:
                assert s==2 and h.get(n,0)%2==1
                return None,dict(reason='s2 polynomial low-coefficient ideal obstruction',witness=[n,f.numerator,f.denominator,int(h[n])])
            v=(A*A*g.get(n//2,0)if n%2==0 else 0)+f
            if v:g[n]=v
    G=gamma(2,s,h,g)
    C=shift(G,-t)
    assert all(v.denominator==1 and v%2==0 and(base=='laurent'or e>=0)for e,v in C.items())
    return g,dict(reason='constructive all-prime cubic lift',gamma2=encode(G))
def check_frob(p,s,c,gamma_p):
    # In original epsilon coordinates coefficient c_p=t^(tau(p−3)) gamma_p.
    a=shift(gamma_p,c['twist']*(p-3))
    if any(v.denominator!=1 or(c['base']=='polynomial'and e<0)for e,v in a.items()):return False
    if p==3:return a.get(0,0)%3==1 and all(e==0 or v%3==0 for e,v in a.items())
    return all(v%p==0 for v in a.values())
def literal(p,m, q,n):
    # actual unnormalized epsilon^4 substitution, independent of K/P formula
    a,b,c=m;x,y,z=n
    ap,bp,cp=sub(x,p),sub(y,p),sub(z,p)
    a2=prod(a,a);a3=prod(a2,a)
    return prod(ap,a),add(prod(ap,b),prod(bp,a2)),add(add(prod(ap,c),scale(prod(bp,prod(a,b)),2)),prod(cp,a3))
def original(p,s,t,B,G):
    a=p**s;return ({t*(p-1):F(a)},shift(B,t*(p-2)),shift(G,t*(p-3)))
def fixed(c,h,B,G2):
    A=2**c['power'];s=c['power'];C2=add(G2,scale(P(A,B),-1))
    if not check_frob(2,s,c,G2):
        return dict(status='refused',reason='specified cubic prime2 coefficient violates integral Frobenius/support')
    ob=E(A,C2);g=solveK(A,C2);assert bool(ob)==(g is None)
    if g is None:
        # independent direct prime3 coefficient equation, not using g
        target=K(3**s,3,C2);assert solveK(A,target)is None and E(A,target)
        return dict(status='counterexample',reason='cubic dyadic orbit obstruction',orbit=encode(ob),independent_inconsistent=1)
    tests=[];maps={2:original(2,s,c['twist'],B,G2)}
    for p in (3,5,7):
        a=p**s;bp=H.L(a,p,h);gp=gamma(p,s,h,g)
        Cq=solveK(A,K(a,p,C2));assert Cq==K(a,p,g) and gp==add(Cq,P(a,bp))
        maps[p]=original(p,s,c['twist'],bp,gp)
        tests.append(dict(prime=p,admitted=check_frob(p,s,c,gp),gamma=encode(gp)))
    pairs=0
    for p,q in ((2,3),(2,5),(3,5),(2,7),(3,7),(5,7)):
        assert literal(p,maps[p],q,maps[q])==literal(q,maps[q],p,maps[p]);pairs+=1
    nonconst=all(v.denominator==1 for n,v in g.items()if n)
    b0=B[0];z=G2.get(0,F(0))
    cond=(4*(z-P(A,B)[0])+P(3,H.L(3,3,h)).get(0,F(0)))%3==1 if s==1 else b0%3!=0 if s==2 else False
    exact=nonconst and cond and s in(1,2)
    assert exact==all(x['admitted']for x in tests)
    assert tests[0]['admitted']==exact
    # Extra literal held-out primes only for admitted family; all-prime formula
    # is proved analytically, not inferred from these finite checks.
    held=0
    if exact:
        for p in (11,13):
            a=p**s;bp=H.L(a,p,h);gp=gamma(p,s,h,g);assert check_frob(p,s,c,gp)
            m=original(p,s,c['twist'],bp,gp)
            assert literal(2,maps[2],p,m)==literal(p,m,2,maps[2]);held+=1;pairs+=1
    # Deliberately tamper gamma3 by +epsilon³; should break commutation.
    m=maps[3];bad=(m[0],m[1],add(m[2],{0:F(1)}));assert literal(2,maps[2],3,bad)!=literal(3,bad,2,maps[2])
    return dict(status='pass'if exact else 'counterexample',reason='all-prime fixed cubic criterion'if exact else('nonconstant cubic denominator'if not nonconst else 'prime3 cubic constant congruence'),
                g=encode(g),tests=tests,independent_solves=3,literal_pairs=pairs,heldout=held,tamper=True)
def generate():
    rng=random.Random(310050173);seen=set()
    for i in range(16000):
        while True:
            if i<8000:
                mode='existential';s=rng.choice([1,2,4]);base='polynomial'if i%3 else 'laurent';t=rng.randrange(0,13)if base=='polynomial'else rng.randrange(-8,9)
            else:
                mode='specified';s=2 if 13000<=i<14000 else 1 if 14000<=i<15000 else rng.choice([1,2])
                base='laurent'if 14000<=i<15000 or i%3==0 else 'polynomial';t=rng.randrange(0,11)if base=='polynomial'else rng.randrange(-8,9)
            A=2**s;b0=rng.randrange(-20001,20002,2)
            h={0:F(b0,A*(A-1))};pool=list(range(1,51))if base=='polynomial'else [n for n in range(-50,51)if n]
            for n in rng.sample(pool,rng.randrange(1,6)):
                h[n]=F(rng.choice([x for x in range(-17,18)if x]))
            # Guarantee eligible quotient for fixed-candidate testing (unless
            # explicit wrong gamma2 condition is the targeted obstruction).
            c=dict(base=base,twist=t,power=s,beta2=encode(H.L(A,2,h)),mode=mode)
            B=decode(c['beta2'])
            if mode=='specified':
                g,w=construct(c,h,B)
                if g is None:continue
                allowed=[n for n in pool if (base=='laurent'or n>=max(1,t))]
                for n in rng.sample(allowed,rng.randrange(1,min(4,len(allowed))+1)):
                    g[n]=g.get(n,0)+rng.choice([x for x in range(-11,12)if x])
                    if not g[n]:del g[n]
                if base=='laurent'or t==0:
                    g[0]+=F(6*rng.randrange(-7,8),A*(A*A-1))
                G2=gamma(2,s,h,g)
                assert check_frob(2,s,c,G2)
                if 12000<=i<13000:
                    n=rng.choice(allowed);G2=add(G2,{n:F(rng.choice([-10,-6,2,6,10]))})
                elif 13000<=i<14000:
                    n=rng.choice(allowed);g[n]=g.get(n,0)+F(1,2);G2=gamma(2,s,h,g)
                elif 14000<=i<15000:
                    # alter even gamma2 constant by2, retains prime2 but changes q3 residue
                    G2=add(G2,{0:F(2)})
                elif i>=15000:
                    n=rng.choice(allowed);G2=add(G2,{n:F(1)})
                # Input actual original c2, not solution g.
                c['cubic2']=encode(shift(G2,-t))
            key=json.dumps(c,sort_keys=True)
            if key not in seen:seen.add(key);break
        yield i,c
def run_case(i,c):
    B=decode(c['beta2']);s=c['power'];A=2**s
    h=H.solve_L(A,B);assert h is not None and not H.orbit(A,B) and all(v.denominator==1 for n,v in h.items()if n)
    if c['mode']=='existential':
        g,w=construct(c,h,B)
        if g is None:return dict(id=i,input=c,status='counterexample',**w)
        G2=decode(w['gamma2']);r=fixed(c,h,B,G2);assert r['status']=='pass'
        r['constructed_gamma2']=w['gamma2']
    else:
        G2=shift(decode(c['cubic2']),c['twist']);r=fixed(c,h,B,G2)
        want='pass'if i<12000 else 'refused'if i>=15000 else 'counterexample'
        assert r['status']==want,(i,c,r['status'],r['reason'])
    return dict(id=i,input=c,**r)
def prior():
    path=ROOT.parents[1]/'bridge10000/extension/cases.json'
    if not path.exists():return None
    old=json.loads(path.read_text());rows=[];cnt=Counter()
    for x in old:
        if not x.get('epsilon4')or x['epsilon4']['obstruction']:continue
        c=x['input'];B=decode(c['beta2']);h=H.solve_L(2**c['power'],B);g,w=construct(c,h,B)
        if g is None:r=dict(status='counterexample',**w)
        else:
            r=fixed(c,h,B,decode(w['gamma2']));assert r['status']=='pass';r['constructed_gamma2']=w['gamma2']
        rows.append(dict(prior_id=x['id'],**r));cnt[r['status']]+=1
    assert len(rows)==209
    out=dict(counts=dict(cnt),rows=rows)
    (ROOT/'prior209.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
    print('prior209',dict(cnt),flush=True)
def main():
    prior();seen=set();cnt=Counter();start=time.time()
    # Streaming compact array, complete rename only after all cases pass.
    path=ROOT/'cases.json.tmp'
    with path.open('w') as f:
        f.write('[');first=True
        for i,c in generate():
            key=json.dumps(c,sort_keys=True,separators=(',',':'));assert key not in seen;seen.add(key)
            r=run_case(i,c);cnt[r['status']]+=1
            if not first:f.write(',')
            f.write(json.dumps(r,separators=(',',':')));first=False
            if i%1000==0:print(i,dict(cnt),round(time.time()-start,3),flush=True);f.flush()
        f.write(']\n')
    assert len(seen)==16000;path.replace(ROOT/'cases.json')
    print(dict(cnt),time.time()-start,flush=True)
if __name__=='__main__':main()
