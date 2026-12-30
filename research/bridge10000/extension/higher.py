"""Exact cubical nilpotent relative Frobenius lifts, IDs0000..1599."""
import json,random,time,math
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
ROOT=Path(__file__).parent
def add(a,b):
    z=a.copy()
    for e,v in b.items():
        w=z.get(e,0)+v
        if w:z[e]=w
        else:z.pop(e,None)
    return z
def scale(a,c):return {e:v*c for e,v in a.items()if v*c}
def prod(a,b):
    z={}
    for e,v in a.items():
        for f,w in b.items():z[e+f]=z.get(e+f,0)+v*w
    return {e:v for e,v in z.items()if v}
def shift(a,k):return {e+k:v for e,v in a.items()}
def sub(a,p):return {e*p:v for e,v in a.items()}
def L(a,p,h):return add(scale(sub(h,p),a*a),scale(h,-a))
def encode(h):return [[e,F(v).numerator,F(v).denominator]for e,v in sorted(h.items())]
def decode(a):return {e:F(n,d)for e,n,d in a if n}
def oddpart(e):
    assert e
    i=(abs(e)&-abs(e)).bit_length()-1
    return e//(1<<i),i
def orbit(a,R):
    z={}
    for e,v in R.items():
        if e:
            o,i=oddpart(e);z[o]=z.get(o,0)+v/F(a**i)
    return {o:v for o,v in z.items()if v}
def solve_L(a,R):
    # Independent triangular coefficient recurrence; finite support tested
    # directly at each last dyadic exponent, without orbit functional.
    assert a not in(0,1);out={}
    if R.get(0):out[0]=R[0]/F(a*(a-1))
    groups={}
    for e,v in R.items():
        if e:
            o,i=oddpart(e);groups.setdefault(o,{})[i]=v
    for o,seq in groups.items():
        prev=F(0)
        for i in range(max(seq)+1):
            h=a*prev-seq.get(i,0)/F(a)
            if h:out[o*(1<<i)]=h
            prev=h
        if prev:return None
    assert L(a,2,out)==R
    return out
def admissible(h,p,base,twist):
    original=shift(h,twist*(p-2))
    integral=all(v.denominator==1 for v in original.values())
    support=base=='laurent'or all(e>=0 for e in original)
    if p==2:
        frob=integral and original.get(0,0)%2==1 and all(e==0 or v%2==0 for e,v in original.items())
    else:frob=integral and all(v%p==0 for v in original.values())
    return integral,support,frob
def literal_comp(p,ap,bp,q,aq,bq):
    # Actual substitution on epsilon in A[e]/e³ with t→t^p, not normalized L.
    return prod(sub(aq,p),ap),add(prod(sub(aq,p),bp),prod(sub(bq,p),prod(ap,ap)))
def unnormalize(p,a,b,twist):
    return ({twist*(p-1):F(a)}if a else {}),shift(b,twist*(p-2))
def check_actual(maps,twist):
    pairs=0
    for p,(a,b)in sorted(maps.items()):
        ap,bp=unnormalize(p,a,b,twist)
        for q,(x,y)in sorted(maps.items()):
            if q<=p:continue
            aq,bq=unnormalize(q,x,y,twist)
            assert literal_comp(p,ap,bp,q,aq,bq)==literal_comp(q,aq,bq,p,ap,bp)
            pairs+=1
    return pairs
def generate():
    rng=random.Random(301805137);seen=set()
    for i in range(1600):
        while True:
            base='polynomial'if i%3==0 else 'laurent';twist=rng.randrange(0,7)if base=='polynomial'else rng.randrange(-6,7)
            h={}
            if i<400:
                s=rng.choice([1,2,4]);kind='constructive_full'
            elif i<800:
                s=rng.choice([1,2,4]);kind='orbit_obstruction'
            elif i<1100:
                s=rng.choice([2,4]);kind='nonconstant_denominator'
            elif i<1400:
                s=rng.choice([3,5,6,7,8,9,10,11,12,16,20]);kind='exponent_obstruction'
            elif i<1500:
                s=rng.choice([1,2,4]);kind='frob2_violation'
            else:
                s=0;kind='degenerate_valid'if i<1550 else 'degenerate_forbidden_odd'
            if s:
                a=2**s;b0=rng.randrange(-3001,3002,2)
                h[0]=F(b0,a*(a-1))
                pool=list(range(1,35))if base=='polynomial'else [x for x in range(-34,35)if x]
                for e in rng.sample(pool,rng.randrange(1,5)):h[e]=F(rng.choice([x for x in range(-13,14)if x]))
                if kind=='nonconstant_denominator':
                    e=rng.choice(list(k for k in h if k));h[e]+=F(1,2)
                B=L(a,2,h)
                if kind=='orbit_obstruction':
                    e=rng.choice(pool);B=add(B,{e:F(rng.choice([-10,-6,-2,2,6,10]))})
                if kind=='frob2_violation':
                    e=0 if i%2 else rng.choice(pool);B=add(B,{e:F(1)})
                assert all(v.denominator==1 for v in B.values())
            else:
                B={0:F(rng.randrange(-1001,1002,2))}
                pool=list(range(1,20))if base=='polynomial'else [x for x in range(-20,21)if x]
                for e in rng.sample(pool,rng.randrange(1,4)):B[e]=F(rng.choice([-8,-6,-4,-2,2,4,6,8]))
            c=dict(base=base,twist=twist,power=s,beta2=encode(B),family='zero_slopes'if s==0 else 'prime_power_slopes')
            if s==0:c['odd_slope_power']=0 if kind=='degenerate_valid'else rng.choice([1,2,3])
            # Kind is not part of uniqueness; input coefficients and map family are.
            key=json.dumps(c,sort_keys=True)
            if key not in seen:seen.add(key);break
        yield i,c,kind
def v3(x):
    x=F(x)
    if not x:return 10000
    n,d=abs(x.numerator),x.denominator;k=0
    while n%3==0:n//=3;k+=1
    while d%3==0:d//=3;k-=1
    return k
def cubic_receipt(c,h,B):
    # For eta^4=0, eta-h eta² eliminates quadratic term over Q.
    # Gamma_p = gamma_p - cross_p, with cross_p=2 a_p beta_p h(t^p).
    # At exponent0, compatibility gives gamma_3,0 = ratio*gamma_2,0 + offset.
    s=c['power'];A=2**s;a=3**s
    cross2=scale(prod(B,sub(h,2)),2*A).get(0,F(0))
    cross3=scale(prod(L(a,3,h),sub(h,3)),2*a).get(0,F(0))
    ratio=F(a**3-a,A**3-A);offset=cross3-ratio*cross2
    b0=B[0];obstruct=False;reason='constant condition does not decide extension'
    if s==4:
        assert v3(ratio)>=1 and v3(offset)>=1
        obstruct=True;reason='all integral gamma2 force gamma3 constant 0 mod3'
    elif s==2:
        assert v3(ratio)>=1 and v3(offset-b0*b0)>=1
        if b0%3==0:obstruct=True;reason='even slope p² with beta2 constant divisible3'
    elif c['base']=='polynomial' and c['twist']>0:
        assert offset==b0*b0
        # gamma2=t^twist*c2, so constant necessarily zero.
        if b0%3==0:obstruct=True;reason='p slope positive polynomial twist forces gamma2 constant zero'
    return dict(obstruction=obstruct,reason=reason,ratio=encode({0:ratio}),offset=encode({0:offset}),cross2=encode({0:cross2}),cross3=encode({0:cross3}))

def run_case(i,c,kind):
    B=decode(c['beta2']);s=c['power'];twist=c['twist'];base=c['base']
    ints,sup,frob=admissible(B,2,base,twist)
    if not (ints and sup and frob):
        assert kind=='frob2_violation'
        return dict(id=i,input=c,status='refused',kind=kind,reason='prime2 congruence epsilon² fails',frob2=[ints,sup,frob])
    if not s:
        if c['odd_slope_power']==0:
            # All slopes zero; arbitrary higher coefficients allow explicit all-prime family.
            # beta_p=p * beta2(t) for odd p, unnormalized with common twist.
            maps={2:(0,B)}
            for q in (3,5,7,11,13):
                Q=scale(B,q);assert all(admissible(Q,q,base,twist));maps[q]=(0,Q)
            pairs=check_actual(maps,twist)
            return dict(id=i,input=c,status='pass',kind=kind,reason='all-zero linear slopes: any admissible quadratic maps commute',literal_pairs=pairs,full_family_proof=True)
        a3=3**c['odd_slope_power'];R=L(a3,3,B)
        assert R and kind=='degenerate_forbidden_odd'
        # L_a nonzero on any β2 satisfying prime2 congruence; β3 drops out entirely.
        return dict(id=i,input=c,status='counterexample',kind=kind,reason='zero even slope forbids nonzero odd slope',residual=encode(R))
    a=2**s;E=orbit(a,B);h=solve_L(a,B)
    assert bool(E)==(h is None)
    if h is None:
        R=L(3**s,3,B);oracle=solve_L(a,R);assert oracle is None and orbit(a,R)
        assert kind=='orbit_obstruction'
        return dict(id=i,input=c,status='counterexample',kind=kind,reason='nonzero dyadic orbit invariant: no rational odd lift',orbit_invariant=encode(E),odd3_residual_orbit=encode(orbit(a,R)))
    maps={2:(a,B)};tests=[];good=True
    for p in (3,5,7):
        ap=p**s;Q=L(ap,p,h);oracle=solve_L(a,L(ap,p,B));assert oracle==Q
        t=admissible(Q,p,base,twist);good &= all(t)
        maps[p]=(ap,Q);tests.append(dict(prime=p,integral=t[0],support_ok=t[1],frob=t[2],beta=encode(Q)))
    pairs=check_actual(maps,twist)
    # Analytic all-prime condition; higher primes are not its evidence.
    nonconstant=all(v.denominator==1 for e,v in h.items()if e)
    h0=h.get(0,F(0));D=h0.denominator
    assert h0*a*(a-1)==B[0] and B[0]%2==1
    const_condition=s in(1,2,4) and D%a==0 and (a-1)%(D//a)==0 and (D//a)%2==1
    full=nonconstant and const_condition and (base=='laurent'or all(e>=0 for e in h))
    assert full==good==all(all(admissible(t[1],p,base,twist))for p,t in maps.items())
    extra=0
    if full:
        for p in (11,13):
            ap=p**s;Q=L(ap,p,h);assert all(admissible(Q,p,base,twist))
            assert solve_L(a,L(ap,p,B))==Q
            maps[p]=(ap,Q);extra+=1
        pairs=check_actual(maps,twist)
    # Wrong coefficient perturbation changes literal odd commutation.
    a3,Q=maps[3];bad=add(Q,{19:F(1)})
    ap,bp=unnormalize(2,a,B,twist);aq,bq=unnormalize(3,a3,bad,twist)
    assert literal_comp(2,ap,bp,3,aq,bq)!=literal_comp(3,aq,bq,2,ap,bp)
    assert (kind=='constructive_full')==full,(i,c,kind,full,h)
    return dict(id=i,input=c,status='pass'if full else 'counterexample',kind=kind,
        reason='exact full-prime analytic criterion'if full else('nonconstant rational obstruction'if not nonconstant else 'constant 2-adic exponent obstruction'),
        h=encode(h),prime_maps=tests,literal_pairs=pairs,independent_solves=3+extra,heldout=extra,nonconstant_integral=nonconstant,full_family_proof=full,tamper_rejected=True,epsilon4=cubic_receipt(c,h,B)if full else None)
def main():
    rows=[];cnt=Counter();start=time.time()
    for i,c,k in generate():
        r=run_case(i,c,k);rows.append(r);cnt[r['status']]+=1
        if i%100==0:print(i,dict(cnt),round(time.time()-start,3),flush=True)
    assert [r['id']for r in rows]==list(range(1600))
    assert len({json.dumps(x['input'],sort_keys=True)for x in rows})==1600
    (ROOT/'cases.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    print(dict(cnt),time.time()-start,flush=True)
if __name__=='__main__':main()
