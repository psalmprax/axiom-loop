"""Independent referee: literal virtual line W coefficients via signed binomial,
not Newton exterior-series oracle used by author."""
from itertools import product
from math import comb
from fractions import Fraction
from collections import Counter
import json
from pathlib import Path
ROOT=Path(__file__).parent
def sb(n,k):
    if n>=0:return comb(n,k)if k<=n else 0
    return (-1)**k*comb(-n+k-1,k)
def pmul(a,b,d):
    out={}
    for (i,j),x in a.items():
        for (k,l),y in b.items():
            if j+l<=d:out[i+k,j+l]=out.get((i+k,j+l),0)+x*y
    return {k:v for k,v in out.items()if v}
def literal(r,c):
    d=len(c);cs=[r,*c];W={(0,0):1}
    for j in range(1,d+1):
        nj=sum((-1)**(k-j)*comb(k,j)*cs[k]for k in range(j,d+1))
        if not nj:continue
        X={(1,k):comb(j,k)for k in range(1,j+1)}
        T={(0,0):1};P=T
        for k in range(1,d+1):
            P=pmul(P,X,d)
            for x,v in P.items():T[x]=T.get(x,0)+sb(nj,k)*v
        T={k:v for k,v in T.items()if v}
        W=pmul(W,T,d)
    return W
def main():
    count=Counter()
    for d in range(1,7):
        for c in product(range(-1,2),repeat=d):
          for r in range(d+1):
            W=literal(r,c)
            diag=all(W.get((m,m),0)==0 for m in range(r+1,d+1))
            mixed=all(m<=r for (m,k)in W)
            assert diag==mixed,(r,c,W)
            count['checked']+=1;count['admitted'if mixed else'refused']+=1
    # Independent finite-difference moments from the actual virtual T exponents.
    # Derive forced continuation by literal power sum recurrence.
    examples=[]
    for r,cs,n in [(2,[-2,-2],4),(2,[-2,-1],6),(3,[-2,-1,-2],5)]:
        c=[Fraction(x)for x in cs]
        v=[Fraction(r),*c]
        def p(m):
            return sum(sum((-1)**(k-j)*comb(k,j)*v[k]for k in range(j,len(v)))*j**m for j in range(len(v)))
        P=[Fraction(0)]+[p(i)for i in range(1,r+1)]
        E=[Fraction(1)]
        for m in range(1,r+1):E.append(sum((-1)**(j-1)*E[m-j]*P[j]for j in range(1,m+1))/m)
        for m in range(r+1,n+1):
            nm=sum((-1)**(j-1)*E[j]*P[m-j]for j in range(1,r+1));P.append(nm)
            # literal new T-basis coefficient p_m is old + c_m*m!
            fact=1
            for j in range(1,m+1):fact*=j
            v.append((nm-p(m))/fact)
        examples.append([r,cs,[str(x)for x in v[1:]]])
    assert [x[2][-1]for x in examples]==['-25/3','-217/30','-23/2']
    result=dict(counts=dict(count),examples=examples)
    (ROOT/'peer_morphism.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
