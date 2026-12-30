"""Exact epsilon^5 extension campaign; specified and existential constants
and actual nonconstant integral toric coordinate conjugates.
All input maps and arithmetic are exact integers, except rational prospective lift denominators.
"""
import math,json,random,gzip,time,hashlib
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).parent
def coefficients(s,p):
    if s==1:
        return (168,7*p**3-42*p*p+77*p-42,22*p**3-42*p*p-28*p+48,12*p**3-12)
    return (60480,3*p**7-42*p**5+147*p**3-108*p,68*p**7-252*p**5-168*p**3+352*p,240*p**7-240*p)
def predicted(s,B,C,D):
    return (D+3*B*C)%7==0 if s==1 else (B*C+3*D)%9==0
def lower(s,B,C):
    return (B%2==1 and C%2==0 and ((C+B*B)%3==1 if s==1 else B%3!=0))
def direct(s,B,C,D,p):
    # Independent literal raw substitution coefficients; no normalizing coordinate.
    A=2**s;a=p**s
    bnum=B*a*(a-1);bden=A*(A-1)
    assert bnum%bden==0;b=bnum//bden
    cnum=(a**3-a)*C+2*B*b*(a-A);cden=A**3-A
    assert cnum%cden==0;c=cnum//cden
    assert b%p==0 and c%p==(1 if p==3 else 0)
    dnum=(a**4-a)*D+B*(b*b+2*a*c)+3*C*a*a*b-b*(B*B+2*A*C)-3*c*A*A*B
    den=A**4-A
    # Compare independent direct coefficient solve to closed expression exactly.
    M,x,y,z=COEFF[s,p]
    assert dnum*M==p*den*(x*B**3+y*B*C+z*D)
    return a,b,c,dnum,den
PRIMES=(3,5,7,11,13,17)
COEFF={(s,p):coefficients(s,p)for s in(1,2)for p in PRIMES}
def residue_check():
    receipt={}
    for s,ms in [(1,[8,3,7]),(2,[64,27,5,7])]:
        for m in ms:
            ell=next(k for k in (2,3,5,7)if m%k==0)
            rows=sorted({tuple(x%m for x in coefficients(s,p)[1:])for p in range(m)if math.gcd(p,m)==1}|{tuple(x%m for x in coefficients(s,ell)[1:])})
            receipt[f'{s}:{m}']=rows
    return receipt
def construct(s,B,C):
    if s==1:return next(d for d in range(0,14,2)if predicted(s,B,C,d))
    if C%3:return None
    return next(d for d in range(0,6,2)if predicted(s,B,C,d))
def certify(s,B,C,D):
    assert lower(s,B,C) and D%2==0
    outcomes=[]
    for p in PRIMES:
        a,b,c,n,d=direct(s,B,C,D,p)
        outcomes.append(n%(d*p)==0)
    ok=predicted(s,B,C,D)
    assert outcomes[2 if s==1 else 0]==ok
    assert all(outcomes)==ok
    return ok
def add(*ds):
    o={}
    for d in ds:
        for i,v in d.items():
            n=o.get(i,0)+v
            if n:o[i]=n
            else:o.pop(i,None)
    return o
def sm(a,d):return {i:a*v for i,v in d.items()if a*v}
def mul(a,b):
    o={}
    for i,x in a.items():
        for j,y in b.items():
            o[i+j]=o.get(i+j,0)+x*y
    return {i:x for i,x in o.items()if x}
def shift(p,d):return {p*i:v for i,v in d.items()}
def enc(d):return sorted(d.items())
def make(a,b,c,d,k,n,p):
    # integral chart eta' = eta + k*t^n*eta², exact inverse coefficients.
    u={n:k};u2={2*n:k*k};u3={3*n:k**3};up={p*n:k}
    b1=add({0:b},sm(a*a,up));c1=add({0:c},sm(2*a*b,up))
    d1=add({0:d},sm(b*b+2*a*c,up))
    return (a,add(b1,sm(-a,u)),add(c1,sm(-2,mul(u,b1)),sm(2*a,u2)),
            add(d1,sm(-3,mul(u,c1)),sm(5,mul(u2,b1)),sm(-5*a,u3)))
def comp_quartic(p,m,n):
    # n(t^p,m(eta)), literal coefficient, works rational if necessary.
    a,b,c,d=m;x,y,z,w=n
    yp,zp,wp=shift(p,y),shift(p,z),shift(p,w)
    return add(sm(x,d),mul(yp,add(mul(b,b),sm(2*a,c))),sm(3*a*a,mul(zp,b)),sm(a**4,wp))
def comp_lower(p,m,n):
    a,b,c,d=m;x,y,z,w=n;yp,zp=shift(p,y),shift(p,z)
    return a*x,add(sm(x,b),sm(a*a,yp)),add(sm(x,c),sm(2*a,mul(yp,b)),sm(a**3,zp))
def dyadic(e):
    i=(abs(e)&-abs(e)).bit_length()-1;return e//(1<<i),i
def sparse_orbit_nonzero(A,R):
    # independent finite recurrence solving (A^4 sigma2-A)X=R.
    groups={}
    for e,v in R.items():
        if e:
            o,i=dyadic(e);groups.setdefault(o,{})[i]=v
    for o,g in groups.items():
        # clear denominator A in actual recurrence, we only need terminal zero.
        state=0
        for i in range(max(g)+1):state=A**3*state-g.get(i,0)
        if state:return True
    return False
def validmap(p,m):
    a,b,c,d=m
    return all(v%p==0 for v in b.values()) and all(v%p==0 for e,v in c.items()if p!=3 or e) and (c.get(0,0)%p==1 if p==3 else True) and all(v%p==0 for v in d.values())
def run():
    rng=random.Random(301230105);seen=set();cnt=Counter();total=Counter();start=time.time()
    with gzip.open(ROOT/'cases.jsonl.gz.tmp','wt',compresslevel=3)as out:
      for i in range(160000):
        while True:
          s=1+i%2;B=rng.randrange(-200001,200002,2);C=rng.randrange(-200000,200002,2)
          if not lower(s,B,C):continue
          if i<80000:
              # specified; intentional balanced true/false cases
              D=rng.randrange(-200000,200002,2)
              if i<40000:
                  if s==2 and C%3:continue
                  # ensure prescribed true residue with minimal even adjustment
                  D=next(D+z for z in range(0,42,2)if predicted(s,B,C,D+z))
              elif predicted(s,B,C,D):D+=2
              mode='constant_specified';inp=dict(s=s,beta2=B,cubic2=C,quartic2=D,mode=mode)
          elif i<140000:
              mode='constant_existential';D=construct(s,B,C)
              inp=dict(s=s,beta2=B,cubic2=C,mode=mode)
          else:
              mode='toric_specified';k=rng.choice([x for x in range(-9,10)if x]);n=rng.choice([x for x in range(-16,17)if x]);D=rng.randrange(-20000,20002,2)
              if i<148000 or i>=156000:
                  if s==2 and C%3:continue
                  D=next(D+z for z in range(0,42,2)if predicted(s,B,C,D+z))
              elif predicted(s,B,C,D):D+=2
              m=make(2**s,B,C,D,k,n,2)
              if i>=156000:
                  # preserve prime2 Frobenius while inserting independent obstructed dyadic orbit
                  e=abs(n)*37+1;m=(m[0],m[1],m[2],add(m[3],{e:2}))
              inp=dict(s=s,beta2=enc(m[1]),cubic2=enc(m[2]),quartic2=enc(m[3]),mode=mode)
          key=json.dumps(inp,separators=(',',':'));h=hashlib.sha256(key.encode()).digest()
          if h not in seen:seen.add(h);break
        total[mode]+=1
        if mode=='constant_existential':
            if D is None:
                # actual all possible D mod 6 provide no legal prime3 map.
                assert s==2 and C%3 and all(not certify(s,B,C,d)for d in range(0,6,2))
                status='counterexample';reason='no integral quartic lift: cubic2 not divisible by3'
                witness=[B%3,C%3];total['independent_prime_checks']+=18
            else:
                assert certify(s,B,C,D);status='pass';reason='constructive all-prime quartic constant lift';witness=D;total['independent_prime_checks']+=6
        elif mode=='constant_specified':
            ok=certify(s,B,C,D);assert ok==(i<40000)
            status='pass'if ok else'counterexample';reason='all-prime quartic criterion'if ok else('prime7 quartic residue'if s==1 else'prime3 quartic residue')
            witness=(D+3*B*C)%7 if s==1 else (B*C+3*D)%9;total['independent_prime_checks']+=6
        else:
            assert certify(s,B,C,D)==(i<148000 or i>=156000);total['independent_prime_checks']+=6
            assert m[1].get(0,0)%2==1 and all(v%2==0 for e,v in m[1].items()if e)
            assert all(v%2==0 for v in m[2].values())and all(v%2==0 for v in m[3].values())
            critical=7 if s==1 else 3
            # One critical and one fresh heldout native coefficient substitution.
            for p in (critical,11):
                a,b,c,v,den=direct(s,B,C,D,p)
                q=make(a,b,c,F(v,den),k,n,p)
                assert comp_lower(2,m,q)==comp_lower(p,q,m)
                if i>=156000:
                    # Direct quartic commutator residual in actual coordinates:
                    # expected required additional q lift solves L4_2 X = negative residual.
                    residual=add(comp_quartic(2,m,q),sm(-1,comp_quartic(p,q,m)))
                    assert sparse_orbit_nonzero(2**s,residual)
                    total['inconsistent_literal_orbit']+=1
                else:
                    assert comp_quartic(2,m,q)==comp_quartic(p,q,m)
                    admitted=all(v.denominator==1 and v%p==0 for v in q[3].values())
                    assert admitted==(p!=critical or i<148000)
                total['literal_toric_pairs']+=1
            if i>=156000:status='counterexample';reason='nonzero dyadic orbit forbids any rational commuting odd quartic lift'
            elif i>=148000:status='counterexample';reason='integral coordinate conjugation transports prime obstruction'
            else:status='pass';reason='integral coordinate conjugate of all-prime extension'
            witness=[B,C,D,k,n]
        cnt[status]+=1;total[reason]+=1
        out.write(json.dumps(dict(id=i,input=inp,status=status,reason=reason,witness=witness),separators=(',',':'))+'\n')
        if i%10000==0:print(i,dict(cnt),round(time.time()-start,2),flush=True)
    (ROOT/'cases.jsonl.gz.tmp').replace(ROOT/'cases.jsonl.gz')
    assert len(seen)==160000
    summary=dict(counts=dict(cnt),details=dict(total),residue_rows=residue_check(),seconds=time.time()-start)
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
if __name__=='__main__':run()
