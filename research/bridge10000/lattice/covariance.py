"""Additional independent finite-orbit oracle and rational chart covariance.
Not additional counted cases; operates on the original case manifest."""
import json,random,time,itertools,hashlib
from pathlib import Path
import sympy as sp
from crt_bridge import *
from run import random_unimod,tri_member,direct_idx,direct_member,bareiss,oracle_local
P=Path(__file__).parent
def closure(r,n):
 m=r['p']**r['a'];G=r['generators'];U={tuple([0]*n)}
 for j in range(len(G[0])):
  v=[G[i][j] for i in range(n)]
  # Only additive subgroup closure; no normal forms or determinants.
  U={tuple((u[i]+k*v[i])%m for i in range(n))for u in U for k in range(m)}
 return U
def main():
 t=time.monotonic();rows=json.loads((P/'cases.json').read_text());count=0;points=0;globals_=0;global_points=0;basis_checks=0;scales=0;ref_checks=0;diag=[]
 for z in rows:
  if z['status']=='refused' and z.get('input',{}).get('kind')=='invalid conductor':
   B=mat(z['input']['source_basis']);n=B.rows;idx,c=direct_idx(B,n);assert idx>1
   ws=[]
   for j in range(n):
    v=[int(i==j)for i in range(n)];ok,m=direct_member(B,v,n,idx);c+=m
    if not ok:ws=v;break
   assert ws;z['independent_conductor_witness']=ws;z['adverse_minor_checks']=c;ref_checks+=c
  if z['status']!='pass':continue
  data=z['input']['local_charts'];n,N,D,ls=validate(data);H=mat(z['certificate']['integral_hnf']);rng=random.Random(631000+z['id'])
  U=random_unimod(n,rng);new=[]
  for r in ls:
   m=r['p']**r['a'];G=from_matrix_cols(n,r['generators']);new.append({'p':r['p'],'a':r['a'],'generators':arr(residues(U*G,m))})
  curved=reconstruct(dict(n=n,N=N,D=D,locals=new));HH=mat(curved['integral_hnf']);assert curved['index']==z['certificate']['index']
  # Independent exact literal basis inclusion + determinant proves covariance.
  for j in range(n):assert tri_member(HH,[int(x)for x in (U*H)[:,j]])
  assert abs(bareiss(arr(HH)))==abs(bareiss(arr(H)))
  basis_checks+=n
  # Different denominator/conductor coordinates, exact same rational lattice.
  a=rng.choice([2,3,11]);d2=extract(a*H,a*N,a*D);r2=reconstruct(d2);H2=mat(r2['integral_hnf'])
  assert H2==a*H and r2['index']==z['certificate']['index']*a**n
  for j in range(n):assert H2[:,j]/(a*D)==H[:,j]/D
  scales+=1
  checks=[];sets=[]
  for r,cert in zip(ls,z['certificate']['locals']):
   m=r['p']**r['a']
   if m**n>4096:sets.append(None);continue
   S=closure(r,n);assert m**n==len(S)*cert['index'];assert () not in S
   # Compare every residue to global local preimage HNF membership, independent subgroup closure.
   K=mat(cert['preimage_hnf'])
   for x in itertools.product(range(m),repeat=n):assert (x in S)==tri_member(K,x)
   count+=1;points+=m**n;sets.append(S);checks.append({'p':r['p'],'a':r['a'],'residue_space':m**n,'subgroup_size':len(S)})
  if N**n<=4096 and all(s is not None for s in sets):
   for x in itertools.product(range(N),repeat=n):
    ix=all(tuple(y%(r['p']**r['a'])for y in x)in s for r,s in zip(ls,sets))
    assert ix==tri_member(H,x)
   globals_+=1;global_points+=N**n
  z['covariance']={'unimodular_chart':arr(U),'transported_hnf':arr(HH),'rational_scale':a,'scaled_conductor':a*N,'scaled_denominator':a*D,'scaled_hnf':arr(H2),'finite_local_closure_checks':checks}
  if len(diag)<10:diag.append({'id':z['id'],'n':n,'N':N,'D':D,'scale':a})
  if z['id']%100==99:print(z['id'],count,points,globals_,global_points,time.monotonic()-t,flush=True)
 f=P/'cases.json';tmp=P/'cases.tmp';tmp.write_text(json.dumps(rows,separators=(',',':')));tmp.replace(f)
 out={'valid_cases':scales,'ambient_basis_column_checks':basis_checks,'rational_denominator_reencodings':scales,'fully_enumerated_local_subgroups':count,'local_residue_membership_checks':points,'fully_enumerated_global_quotients':globals_,'global_residue_membership_checks':global_points,'invalid_conductor_adverse_minor_checks':ref_checks,'case_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'seconds':time.monotonic()-t}
 (P/'covariance-receipt.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
if __name__=='__main__':main()
