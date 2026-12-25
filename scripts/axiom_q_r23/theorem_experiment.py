"""Generate and independently verify finite certificates for theorem schemas."""
import json,math,itertools
from pathlib import Path
from apedp_dyn.support_certificate import support_coefficients,verify_multiplicity

from scientia_x.support_conjectures import conjectures,GRAMMAR
training=[(m,t) for m in range(1,16) for t in range(1,m+1)]
holdout=[(m,t) for m in range(17,97) for t in sorted(set([1,2,3,m//2,m-1,m]))]
holdout.extend([(127,35),(255,35),(4095,35),(4095,1)])
records=conjectures(training,holdout,support_coefficients)
for row in records:
    if row['counterexample'] is None:
        assert 'holdout_counterexample' not in row
        for m,t in holdout:
            verify_multiplicity(m,t,[0]+[GRAMMAR[row['candidate']](m,t,k) for k in range(1,t+1)])
# Test the double-counting identities independently for every valid triple
# in a bounded integer range. The general derivation is in README.
count=0
for m in range(1,48):
    for w in range(1,m+1):
        for j in range(w,m+1):
            lhs=sum(math.comb(m-w,k-w)*math.comb(m-k,j-k) for k in range(w,j+1))
            rhs=math.comb(m-w,j-w)*(1<<(j-w))
            assert lhs==rhs;count+=1
c=support_coefficients(4095,35);N=sum(math.comb(4095,k) for k in range(1,36) if c[k])
# Explicit contract counterexamples for insufficient syndrome count and zero/
# repeated evaluation points; GF(2) suffices for zero and duplicate points.
# GF(8) insufficient syndromes: S1=1 can come from e=1 at root 1 or e=5 at root 2 (2*5=1).
out=dict(grammar=records,integer_double_counting_instances=count,
    full_size={'m':4095,'t':35,'selected_sizes':[k for k in range(1,36) if c[k]],'support_count':str(N),
          'decimal_digits':len(str(N)),'status':'REJECT_ENUMERATION_SCALE'},
    assumption_counterexamples=[
        dict(relaxed='nonzero evaluation point',field='GF(2)',points=[0],syndrome=[0,0],distinct_errors=[[0],[1]]),
        dict(relaxed='distinct evaluation points',field='GF(2)',points=[1,1],syndrome=[1,1],distinct_errors=[[1,0],[0,1]]),
        dict(relaxed='n>=2t',field='GF(8), primitive polynomial x^3+x+1',points=[1,2],syndrome=[1],distinct_errors=[[1,0],[0,5]])
    ])
def mul(a,b,poly):
    ans=0;limit=1<<(poly.bit_length()-1)
    while b:
        if b&1:ans^=a
        b>>=1;a<<=1
        if a&limit:a^=poly
    return ans
for ex in out['assumption_counterexamples']:
    poly=0b1011 if 'GF(8)' in ex['field'] else 0b11
    def syn(e):
        v=[]
        for k in range(1,len(ex['syndrome'])+1):
            a=0
            for point,val in zip(ex['points'],e):
                p=1
                for _ in range(k):p=mul(p,point,poly)
                a^=mul(p,val,poly)
            v.append(a)
        return v
    assert all(syn(e)==ex['syndrome'] for e in ex['distinct_errors'])
Path('r23/theorems.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
