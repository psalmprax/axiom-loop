"""Independent referee of infinite integral continuation, exact adversarial examples."""
from math import factorial,comb,isqrt
from collections import Counter
import json
from pathlib import Path
ROOT=Path(__file__).parent
def numerators(S,Q,n):
    # literal trace of falling-factorial product of companion matrix, not moment recurrence.
    a,b,c,d=1,0,0,1;fac=1
    for k in range(1,n+1):
        j=k-1;fac*=k
        # matrix x [[-j,-Q],[1,S-j]]
        a,b,c,d=-j*a+b,-Q*a+(S-j)*b,-j*c+d,-Q*c+(S-j)*d
        yield k,a+d,fac
def binom_int(a,k):
    if a>=0:return comb(a,k)if k<=a else 0
    return (-1)**k*comb(-a+k-1,k)
def main():
    arbitrary=[]
    for D in range(2,61):
        for a,b in [(0,0),(-7,4),(12,-9)]:
            S=a+b;Q=a*b+factorial(D)
            while S*S-4*Q>=0:Q+=factorial(D)
            first=None
            for k,num,den in numerators(S,Q,400):
                if num%den:
                    first=k;break
            assert first is None or first>D
            arbitrary.append(dict(D=D,a=a,b=b,S=S,Q=str(Q),first_failure=first))
    neg=0
    for a in range(-20,21):
      for b in range(-20,21):
       N=max(0,1-min(a,b));S=a+b;Q=a*b
       for k,num,den in numerators(S,Q,40):
        assert num==den*(binom_int(a,k)+binom_int(b,k));neg+=1
       for k in range(41):
        # exact binomial Vandermonde shift; negative alpha allowed.
        sh=sum(comb(N,j)*(binom_int(a,k-j)+binom_int(b,k-j))for j in range(min(N,k)+1))
        assert sh==binom_int(a+N,k)+binom_int(b+N,k)
    summary=dict(arbitrarily_late_cases=len(arbitrary),first_failures_found=sum(x['first_failure']is not None for x in arbitrary),minimum_margin=min(x['first_failure']-x['D']for x in arbitrary if x['first_failure']is not None),maximum_first_failure=max(x['first_failure']for x in arbitrary if x['first_failure']is not None),split_coefficient_checks=neg,split_shift_checks=41**3,examples=arbitrary)
    (ROOT/'peer_infinite.json').write_text(json.dumps(summary,indent=2)+'\n');print({k:v for k,v in summary.items()if k!='examples'})
if __name__=='__main__':main()
