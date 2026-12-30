"""Literal coefficient solves, independent of compressed cardinality counter."""
from math import gcd
from fractions import Fraction as Q
import json,random,time
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
def evenres(x,m):
    r=x%m;return r+m*(r%2)
def prefix(s,ex,ib,ic,id):
    B=(2 if s==1 else 6)*(ib-100)+1+((2000 if s==1 else 6000)if ex else 0)
    if s==1:
        C=6*(ic-100)+next(x for x in range(0,6,2)if(x+B*B)%3==1)
        D=14*(id-50)+next(x for x in range(0,14,2)if(x+3*B*C)%7==0)
        E=next(x for x in range(0,30,2)if(x+C*C)%3==0 and (3*B**4+3*B*B*C+C*C+2*x-3)%5==0);step=30
    else:
        C=30*(ic-100)+next(x for x in range(0,30,6)if(B*B+x)%5==1)
        D=18*(id-50)+next(x for x in range(0,18,2)if(25*B*C+12*x)%27==0)
        E=next(x for x in range(0,34,2)if(x+B*B*C+11*B*D+6*C*C)%17==0);step=34
    return B,C,D,E,step
def criterion(s,B,C,D,E,F):
    if s==1:return (F+18*B**3*C+26*B*B*D+26*B*C*C+16*B*E+9*C*D)%31==0
    return (22*B**3*C+3*B*B*D+12*B*C*C+27*B*E+36*C*D)%81==0 and (F+2*B**3*C+19*B*B*D+14*B*C*C+23*B*E+22*C*D)%31==0
def choose(s,B,C,D,E):
    if s==2 and (22*B**3*C+3*B*B*D+12*B*C*C+27*B*E+36*C*D)%81:return None
    return next(f for f in range(0,62,2)if criterion(s,B,C,D,E,f))
def direct(s,B,C,D,E,F,p):
    A=2**s;a=p**s
    n=B*a*(a-1);m=A*(A-1);assert n%m==0;b=n//m
    n=(a**3-a)*C+2*B*b*(a-A);m=A**3-A;assert n%m==0;c=n//m
    n=(a**4-a)*D+B*(b*b+2*a*c)+3*C*a*a*b-b*(B*B+2*A*C)-3*c*A*A*B;m=A**4-A;assert n%m==0;d=n//m
    n=(a**5-a)*E+B*(2*a*d+2*b*c)+C*(3*a*a*c+3*a*b*b)+4*D*a**3*b-b*(2*A*D+2*B*C)-c*(3*A*A*C+3*A*B*B)-4*d*A**3*B;m=A**5-A;assert n%m==0;e=n//m
    assert b%p==0 and c%p==(1 if p==3 else 0)and d%p==0 and e%p==(1 if p==5 else 0)
    n=(a**6-a)*F+B*(2*a*e+2*b*d+c*c)+C*(3*a*a*d+6*a*b*c+b**3)+D*(4*a**3*c+6*a*a*b*b)+5*E*a**4*b-b*(2*A*E+2*B*D+C*C)-c*(3*A*A*D+6*A*B*C+B**3)-d*(4*A**3*C+6*A*A*B*B)-5*e*A**4*B
    m=A**6-A
    return (a,b,c,d,e,n,m)
def solvable(s,B,C,D,E):
    # direct raw prime coefficient linear congruence in F=2z; CRT incremental.
    r,m=0,1
    for p in (3,11,31):
        a,b,c,d,e,n,den=direct(s,B,C,D,E,0,p)
        M=den*p;k=2*(a**6-a);rhs=-n;g=gcd(k,M)
        if rhs%g:return False
        x=M//g
        t=(rhs//g)*pow(k//g,-1,x)%x if x>1 else 0
        g=gcd(m,x)
        if (t-r)%g:return False
        q=x//g
        r+=m*((t-r)//g*pow(m//g,-1,q)%q if q>1 else 0);m*=q;r%=m
    return True
def spot():
    rng=random.Random(3012301105);seen=set();cnt=Counter();examples=[];start=time.time()
    for ex in (False,True):
      for s in (1,2):
        for j in range(20000):
          while True:
            ib=rng.randrange(200);ic=rng.randrange(200);id=rng.randrange(100);ie=rng.randrange(1000 if ex else 100);iff=0 if ex else rng.randrange(10)
            inp=(s,ex,ib,ic,id,ie,iff)
            if inp not in seen:seen.add(inp);break
          B,C,D,E,step=prefix(s,ex,ib,ic,id);E+=step*ie
          if ex:
            F=choose(s,B,C,D,E);ok=F is not None
            assert solvable(s,B,C,D,E)==ok;cnt['existential_direct_crt_cases']+=1
          else:
            F=2*(iff-5);ok=criterion(s,B,C,D,E,F)
          if F is not None:
            vals=[]
            for p in (3,5,7,11,17,31,37):
                a,b,c,d,e,n,m=direct(s,B,C,D,E,F,p);vals.append(n%(m*p)==0);cnt['literal_prime_checks']+=1
            assert all(vals)==ok,(inp,(B,C,D,E,F),vals)
          cnt['pass'if ok else'counterexample']+=1
          cnt[f's{s}-'+('exists'if ex else'specified')+'-'+('pass'if ok else'counterexample')]+=1
          if j<3:examples.append(dict(index=inp,B=B,C=C,D=D,E=E,F=F,pass_=ok))
    assert len(seen)==80000
    result=dict(individual_complete_cases=80000,counts=cnt,examples=examples,seconds=time.time()-start)
    (ROOT/'spot.json').write_text(json.dumps(result,indent=2)+'\n');print(result['counts'],result['seconds'])
if __name__=='__main__':spot()
