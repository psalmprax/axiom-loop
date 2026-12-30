"""Independent referee of joint moment rigidity/analytic domain; no author's code."""
from fractions import Fraction as F
from math import factorial,comb
import random,json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
def add(a,b):
    q=[F(0)]*max(len(a),len(b))
    for i,x in enumerate(a):q[i]+=x
    for i,x in enumerate(b):q[i]+=x
    return q
def mul(a,b,cap=6):
    q=[F(0)]*min(len(a)+len(b)-1,cap+1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            if i+j<len(q):q[i+j]+=x*y
    return q
def scale(a,k):return [k*x for x in a]
def interpolate(values):
    out=[F(0)];basis=[F(1)];diff=list(map(F,values))
    for j in range(len(values)):
        out=add(out,scale(basis,diff[0]/factorial(j)))
        basis=mul(basis,[-j,1])
        diff=[y-x for x,y in zip(diff,diff[1:])]
    return out
def trace(S,Q,n,falling=False):
    a,b,c,d=1,0,0,1;out=[2]
    for k in range(n):
        j=k if falling else 0
        a,b,c,d=-j*a+b,-Q*a+(S-j)*b,-j*c+d,-Q*c+(S-j)*d
        out.append(a+d)
    return out
def exponents(a,b,h,choice):
    sx=2*a+h;sy=2*b+2
    px=a*a+(a+h)**2;py=b*b+(b+2)**2
    xy=a*b+(a+h)*(b+2)+[0,-2*h,518400,1][choice]
    return sx,sy,px,py,xy
def projected(a,b,h,choice,u,v,n=6,falling=False):
    sx,sy,px,py,xy=exponents(a,b,h,choice)
    S=sx*u+sy*v;P2=px*u*u+2*xy*u*v+py*v*v
    assert (S*S-P2)%2==0
    return trace(S,(S*S-P2)//2,n,falling)
def joint(a,b,h,choice):
    # Recover homogeneous coefficients from independent exact companion powers at integer directions.
    tr=[projected(a,b,h,choice,1,j)for j in range(7)]
    logs=[[F(1)]];l=[F(0)]+[F((-1)**(j-1),j)for j in range(1,7)]
    for _ in range(6):logs.append(mul(logs[-1],l))
    c={}
    for n in range(7):
        poly=interpolate([tr[j][n]for j in range(n+1)])
        for i,v in enumerate(poly): # coefficient x^(n-i)y^i
            for k,x in enumerate(logs[n-i]):
                for j,y in enumerate(logs[i]):
                    if k+j<=6:
                        c[k,j]=c.get((k,j),0)+v*x*y/factorial(n)
    return c
def binom(a,k):return comb(a,k)if 0<=k<=a else 0
def main():
    rng=random.Random(301230);data={(0,0,1),(1999,1999,1000),(0,1999,2),(1999,0,999)}
    while len(data)<200:data.add((rng.randrange(2000),rng.randrange(2000),rng.randrange(1,1001)))
    cnt=Counter();examples=[]
    for a,b,h in sorted(data):
      for choice in range(4):
        c=joint(a,b,h,choice);cnt['joint_cases']+=1
        if choice<2:
          pairs=((a,b),(a+h,b+2))if choice==0 else((a,b+2),(a+h,b))
          assert all(v==sum(binom(x,k)*binom(y,l)for x,y in pairs)for(k,l),v in c.items())
          cnt['split_cases']+=1
        elif choice==2:
          assert all(F(v).denominator==1 for v in c.values())
          assert (a*b+(a+h)*(b+2)+518400)not in (a*b+(a+h)*(b+2),a*(b+2)+(a+h)*b)
          cnt['finite_nonsplit_cases']+=1
        else:
          assert c[1,2].denominator==2 and (c[2,1].denominator==2)==(h%2==0)
          cnt['joint_refusals']+=1
          if h%2==0:
            for u in range(-6,7):
              for v in range(-6,7):
                t=projected(a,b,h,choice,u,v,3,True)
                assert all(t[k]%factorial(k)==0 for k in range(4));cnt['signed_projection_checks']+=1
            cnt['all_direction_trap_examples']+=1
          else:
            assert projected(a,b,h,choice,1,1,3,True)[3]%6!=0;cnt['odd_h_detection']+=1
        cnt['joint_coefficient_checks']+=len(c)
        if len(examples)<8:examples.append(dict(a=a,b=b,h=h,choice=choice,c12=str(c[1,2]),c21=str(c[2,1])))
    result=dict(counts=dict(cnt),examples=examples)
    (ROOT/'peer_joint.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
