"""Exact compact cyclic check matrix from nonprimitive BCH root geometry."""
from pathlib import Path
import sys,json,hashlib,time,random
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'qos-nexus-qec/rate-bound'))
from bch_codes import gf_mul,dot
from matrices import source,pair

def mod(a,b):
 while a.bit_length()>=b.bit_length():a^=b<<(a.bit_length()-b.bit_length())
 return a
def gcd(a,b):
 while b:a,b=b,mod(a,b)
 return a
def factors(n):
 f=[];d=2
 while d*d<=n:
  if n%d==0:
   f.append(d)
   while n%d==0:n//=d
  d+=1
 if n>1:f.append(n)
 return f
def powgf(x,p,m,poly):
 y=1
 while p:
  if p&1:y=gf_mul(y,x,m,poly)
  x=gf_mul(x,x,m,poly);p>>=1
 return y
def primitive_poly(m):
 for poly in range(2**m+1,2**(m+1),2):
  if powgf(2,2**m,m,poly)!=2:continue
  if any(gcd(powgf(2,2**(m//p),m,poly)^2,poly)!=1 for p in factors(m)):continue
  if any(powgf(2,(2**m-1)//p,m,poly)==1 for p in factors(2**m-1)):continue
  return poly
 raise RuntimeError('primitive polynomial')
def mulpoly(a,b):
 c=0
 while b:
  i=(b&-b).bit_length()-1;c^=a<<i;b^=1<<i
 return c
def divpoly(a,b):
 q=0
 while a.bit_length()>=b.bit_length():
  j=a.bit_length()-b.bit_length();q^=1<<j;a^=b<<j
 return q,a
def reverse(a):return int(bin(a)[2:][::-1],2)
def build(c):
 n,m,t,r=c['n'],c['m'],c['t'],c['r'];poly=primitive_poly(m);alpha=powgf(2,(2**m-1)//n,m,poly);exp=[1]
 for _ in range(n-1):exp.append(gf_mul(exp[-1],alpha,m,poly))
 assert len(set(exp))==n and gf_mul(exp[-1],alpha,m,poly)==1
 roots=set(c['roots']);unseen=roots.copy();g=1;orbits=0
 while unseen:
  e=min(unseen);orb=[];j=e
  while j not in orb:orb.append(j);j=2*j%n
  assert set(orb)<=unseen;unseen-=set(orb);coeff=[1]
  for j in orb:
   z=exp[j];v=[0]*(len(coeff)+1)
   for i,x in enumerate(coeff):v[i]^=gf_mul(x,z,m,poly);v[i+1]^=x
   coeff=v
  assert set(coeff)<={0,1};g=mulpoly(g,sum(x<<i for i,x in enumerate(coeff)));orbits+=1
 assert g.bit_length()==r+1 and not roots&{(-x)%n for x in roots} and set(range(1,2*t+1))<=roots
 h,rest=divpoly((1<<n)|1,reverse(g));assert not rest and h.bit_length()==n-r+1
 H=[h<<i for i in range(r)]
 # H rank r by distinct leading monomials; self orthogonality checks complete using shift differences.
 assert all(dot(h,h<<i)==0 for i in range(r));assert mulpoly(h,reverse(g))==((1<<n)|1)
 # Cyclic dual relation verified algebraically, all root exponents tested independently.
 for e in roots:
  val=0;z=exp[e]
  for j in range(g.bit_length()-1,-1,-1):val=gf_mul(val,z,m,poly)^((g>>j)&1)
  assert not val
 return dict(name=c['name'],n=n,k=c['k'],r=r,m=m,t=t,distance_lower=c['d'],primitive_polynomial=poly,alpha=alpha,alpha_powers=exp,H_generator_hex=hex(h),C_generator_hex=hex(g),H_rows_shift_range=[0,r],actual_root_evaluations=len(roots),actual_frobenius_orbits=orbits,actual_row_orthogonality_shift_classes=r,analytically_covered_row_pairs=r*r,actual_primitive_elements=n,root_exponents=sorted(roots),check_row_weight=h.bit_count())
def run():
 s=json.loads((P/'search.json').read_text())['selected'];a=source(s['types'][0]['m'],s['types'][0]['t'],s['types'][0]);a['logical_X'],a['logical_Z']=pair(a['H'],a['n']);b=build(s['types'][1]);out=dict(passed=True,base=a,outer=b,scope='Actual cyclic dual check matrix H_i=h*x^i (compact row generator), exact binary minimal factors, independent all designated root evaluations, rank by distinct high monomial, all orthogonality shift classes; full outer logical basis not materialized. Classical BCH kernel distance lower via consecutive roots. No active circuit-noise proof.')
 (P/'large_matrix.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in b.items() if k not in ('alpha_powers','root_exponents','H_generator_hex','C_generator_hex')})
if __name__=='__main__':run()
