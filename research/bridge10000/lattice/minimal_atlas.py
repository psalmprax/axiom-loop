"""Find and independently certify minimal finite conductor atlas and rational denominator."""
import json,math,time,hashlib
from pathlib import Path
import sympy as sp
from crt_bridge import *
from run import tri_member,bareiss
P=Path(__file__).parent
def denominator_lcm(A):
 return math.lcm(*(int(x.q)for x in A))
def main():
 t=time.monotonic();rows=json.loads((P/'cases.json').read_text());count=removed_primes=removed_digits=lowered=den_lower=0;old_support=new_support=0;oldN=newN=0;old_rows=new_rows=0
 for z in rows:
  if z['status']!='pass':continue
  data=z['input']['local_charts'];n,N,D,ls=validate(data);H=mat(z['certificate']['integral_hnf']);new=[];es={}
  for r,c in zip(ls,z['certificate']['locals']):
   p,a=r['p'],r['a'];C=mat(c['preimage_hnf'])
   # minimal p-exponent forcing every coordinate generator into local preimage.
   e=next(k for k in range(a+1) if all(tri_member(C,[p**k*int(i==j)for i in range(n)])for j in range(n)))
   if e:assert not all(tri_member(C,[p**(e-1)*int(i==j)for i in range(n)])for j in range(n))
   es[p]=e
   if e:
    m=p**e;new.append({'p':p,'a':e,'generators':arr(residues(from_matrix_cols(n,r['generators']),m))})
   else:removed_primes+=1
   removed_digits+=a-e
  Nmin=prod(p**e for p,e in es.items())
  # Independent exact global criterion: lcm denominators of H^{-1}.
  assert Nmin==denominator_lcm(H.inv()) and N%Nmin==0
  rer=reconstruct(dict(n=n,N=Nmin,D=D,locals=new));assert rer['integral_hnf']==arr(H)
  # Minimal denominator of actual rational lattice; separate invariant.
  g=math.gcd(D,*(abs(int(x))for x in H));Dmin=D//g
  assert Dmin==denominator_lcm(H/D)
  HH=H/g;assert all(x.q==1 for x in HH)
  assert HH/Dmin==H/D
  # If g>1, minimal integral conductor of rescaled atlas recomputed exactly.
  M=denominator_lcm(HH.inv());rr=reconstruct(extract(HH,M,Dmin));assert rr['integral_hnf']==arr(HH)
  z['minimal_atlas']={'old_conductor':N,'minimal_conductor':Nmin,'old_primes':len(ls),'minimal_prime_count':len(new),'minimal_exponents':es,'reconstructed_hnf':rer['integral_hnf'],'old_denominator':D,'minimal_denominator':Dmin,'canonical_rational_numerator_hnf':arr(HH),'canonical_conductor':M,'exact_inverse_denominator_check':True}
  count+=1;lowered+=Nmin<N;den_lower+=Dmin<D;old_support+=len(ls);new_support+=len(new);oldN+=N;newN+=Nmin
  old_rows+=sum(n*len(r['generators'][0])for r in ls);new_rows+=sum(n*len(r['generators'][0])for r in new)
  if z['id']%100==99:print(z['id'],lowered,den_lower,removed_primes,time.monotonic()-t,flush=True)
 f=P/'cases.json';tmp=P/'cases.tmp';tmp.write_text(json.dumps(rows,separators=(',',':')));tmp.replace(f)
 out={'valid_cases':count,'conductor_reductions':lowered,'rational_denominator_reductions':den_lower,'removed_prime_charts':removed_primes,'removed_prime_power_exponent_units':removed_digits,'original_prime_charts':old_support,'minimal_prime_charts':new_support,'original_residue_generator_entries':old_rows,'minimal_residue_generator_entries':new_rows,'original_conductor_sum':oldN,'minimal_conductor_sum':newN,'seconds':time.monotonic()-t,'case_sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
 (P/'minimal-atlas-receipt.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
if __name__=='__main__':main()
