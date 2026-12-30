"""Third method for compact witnesses: direct split quadratic exponential/cosh identity.
No import from primary campaign or its projection oracle."""
from pathlib import Path
from fractions import Fraction as F
from math import factorial,isqrt
from collections import Counter
import json
H=Path(__file__).parent
D=6;W=factorial(D)**2;START=16000000000;TRIPLES=2000*2000*1000
def add(*a):
 o={}
 for p in a:
  for k,v in p.items():o[k]=o.get(k,0)+v
 return {k:v for k,v in o.items()if v}
def sm(a,p):return {k:a*v for k,v in p.items()if a*v}
def mul(a,b):
 z={}
 for (i,j),v in a.items():
  for (k,l),w in b.items():
   if i+j+k+l<=D:z[i+k,j+l]=z.get((i+k,j+l),0)+v*w
 return {k:v for k,v in z.items()if v}
def exp(A):
 P={(0,0):F(1)};Z=dict(P)
 for n in range(1,D+1):P=mul(P,A);Z=add(Z,sm(F(1,factorial(n)),P))
 return Z
def main():
 s=json.loads((H/'summary.json').read_text());ledger=json.loads((H/'sample-ledger.json').read_text());rows=json.loads((H/'witnesses.json').read_text())
 assert s['analytic_domain']['distinct_inputs']==4*TRIPLES and s['analytic_domain']['counts']=={'pass':2*TRIPLES,'counterexample':TRIPLES,'refused':TRIPLES}
 assert s['analytic_domain']['joint_refused_but_all_integer_degree3_projections_integral']==TRIPLES//2
 assert len(ledger)==4 and sum(x['sample_size']for x in ledger)==s['executed_adversarial_panel']['cases']
 seen=set();counts=Counter();x={(k,0):F((-1)**(k-1),k)for k in range(1,D+1)};y={(0,k):F((-1)**(k-1),k)for k in range(1,D+1)}
 for r in rows:
  assert r['id'] not in seen;seen.add(r['id']);q,kind=divmod(r['id']-START,4);a,z=divmod(q,2000*1000);b,h=divmod(z,1000);h+=1
  sx,sy,xx,yy,xy=r['input']['coefficients'];assert sx==2*a+h and sy==2*b+2
  # Decode the axis exponents from exact marginal moments.
  Dx=2*(2*xx+sx)-sx*sx;Dy=2*(2*yy+sy)-sy*sy
  assert Dx==h*h and Dy==4
  match=(a*b+(a+h)*(b+2),a*(b+2)+(a+h)*b)
  assert xy==match[0]+ (0 if kind==0 else -2*h if kind==1 else W if kind==2 else 1)
  P1=add(sm(sx,x),sm(sy,y));P2=add(sm(2*xx+sx,mul(x,x)),sm(2*xy,mul(x,y)),sm(2*yy+sy,mul(y,y)))
  Delta=add(sm(2,P2),sm(-1,mul(P1,P1)))
  # trace(exp(M)) = 2 exp(P1/2) cosh(sqrt(Delta)/2)
  C={(0,0):F(1)};Z=dict(C)
  for n in range(1,D//2+1):C=mul(C,Delta);Z=add(Z,sm(F(1,4**n*factorial(2*n)),C))
  Fser=sm(2,mul(exp(sm(F(1,2),P1)),Z))
  assert [F(W)*Fser.get(tuple(k),0)for k in s['monomial_order']]==r['coeff_scaled']
  split=xy in match;bad=next(((k,l,c)for (k,l),c in sorted(Fser.items(),key=lambda z:(sum(z[0]),z[0][0]))if c.denominator!=1),None)
  status='pass'if split else'counterexample'if bad is None else'refused'
  assert status==r['status']
  if bad:assert [bad[0]+bad[1],bad[0],bad[1],str(bad[2])]==r['first_nonintegral']
  else:assert r['first_nonintegral'] is None
  counts[status]+=1
 out={'analytic_cardinality_recomputed':4*TRIPLES,'analytic_counts':s['analytic_domain']['counts'],'witnesses':len(rows),'witness_counts':dict(counts),'independent_direct_cosh_coefficients':len(rows)*len(s['monomial_order']),'errors':0}
 (H/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
