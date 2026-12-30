"""Same-case extended ambient metric covariance, exact height decomposition,
and canonical fixed-coordinate semantic uniqueness. No cases added."""
import json,hashlib,time,random,math
from pathlib import Path
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form
from embedded_atlas import *
from run import uni,sat_oracle,direct_coords,gram_oracle
P=Path(__file__).parent
def sig(d,res):
 B=res['ambient_numerator_basis'];D=d['D'];g=math.gcd(D,*(abs(x)for row in B for x in row));b=[[x//g for x in row]for row in B];h=arr(hermite_normal_form(sp.Matrix(b)))
 # This is literal canonical ambient lattice plus fixed-coordinate metric,
 # independent of its chosen rank-r generator chart or common denominator.
 return json.dumps([h,D//g,d['M']],separators=(',',':'))
def main():
 t=time.monotonic();rows=[]
 for lo in range(48000,64000,4000):rows.extend(json.loads((P/f'cases-{lo}-{lo+4000}.json').read_text()))
 assert len(rows)==len({z['id']for z in rows})==len({json.dumps(z['input'],sort_keys=True)for z in rows})==16000
 counts={k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')};assert counts=={'pass':12000,'refused':2000,'counterexample':2000,'failed':0}
 sigs=set();pairs=set();all_semantic=set();heights=ambient=offspan=badmetric=0;metric_entries=0;badnorm=0
 for z in rows:
  if z['status']=='refused':
   all_semantic.add('bad:'+json.dumps(z['input'],sort_keys=True));continue
  if z['status']=='counterexample':
   a=sig(z['input']['original'],z['original_certificate']);b=sig(z['input']['altered'],z['altered_certificate'])
   assert a!=b
   pairs.add((a,b));all_semantic.add('pair:'+json.dumps([a,b]));continue
  d=z['input']['atlas'];res=z['certificate'];n=len(d['P']);r=len(d['P'][0]);h=res['chart_hnf'];idx=res['index_in_saturation'];D=d['D']
  s=sig(d,res);sigs.add(s);all_semantic.add('good:'+s)
  # Exact squared covolume = primitive Gram determinant times finite-index² / D^(2r).
  # Local prime exponents multiply to idx; therefore log height decomposes.
  v=Fraction(bareiss(d['claimed_gram'])*idx*idx,D**(2*r))
  assert v==Fraction(res['squared_covolume']);assert idx==prod(l['index']for l in res['locals'])
  heights+=1
  # The missing exact span cannot be repaired by checking all modular charts:
  # off-span N*e_j has identically zero residues at every listed prime.
  j=next(j for j in range(n)if mv(d['P'],mv(d['T'],[int(i==j)for i in range(n)]))!=[int(i==j)for i in range(n)])
  w=[d['N']*int(i==j)for i in range(n)];_,p,dt,_=sat_oracle(d['P']);assert direct_coords(d['P'],w,p,dt)is None and not member(d,res,w)
  assert all(all(x%(l['p']**l['a'])==0 for x in w)for l in d['locals']);offspan+=1
  # True ambient coordinate transformation x' = A x, metric M'=A^-T M A^-1.
  rng=random.Random(31009+z['id']);A,Ai=uni(n,rng);new={
   **d,'P':mm(A,d['P']),'T':mm(d['T'],Ai),'M':mm(mm(tr(Ai),d['M']),Ai)}
  rr=reconstruct(new)
  assert rr['chart_hnf']==h and rr['squared_covolume']==res['squared_covolume'] and rr['ambient_numerator_basis']==mm(A,res['ambient_numerator_basis'])
  assert rr['lattice_gram_numerator']==res['lattice_gram_numerator'];metric_entries+=r*r
  ambient+=1
  # Wrong metric transport negative: leave M fixed in changed ambient coords.
  wrong=mm(mm(tr(new['P']),d['M']),new['P'])
  if wrong!=d['claimed_gram']:
   badmetric+=1
   try:reconstruct({**new,'M':d['M']});raise AssertionError('wrong metric admitted')
   except Refused:pass
  else:badnorm+=1 # accidental invariance, not counted as detected
  z['extended']={'canonical_ambient_basis_hash':hashlib.sha256(s.encode()).hexdigest(),'mixed_covolume_squared':str(v),'offspan_zero_residue_witness':w,'ambient_basis_transform':A,'metric_transport_exact':True,'wrong_metric_detected':wrong!=d['claimed_gram']}
  if z['id']%1000==999:print(z['id'],ambient,badmetric,round(time.monotonic()-t,2),flush=True)
 f=P/'cases.json';f.write_text(json.dumps(rows,separators=(',',':')))
 out={'ids':[48000,63999],'cases':len(rows),'statuses':counts,'unique_literal_inputs':16000,'canonical_fixed_coordinate_valid_objects':len(sigs),'canonical_counterexample_pairs':len(pairs),'distinct_semantic_or_adverse_inputs':len(all_semantic),'oracle_checks':sum(z.get('oracle_checks',0)for z in rows),'member_probes':sum(z.get('member_probes',0)for z in rows),'nonmember_probes':sum(z.get('nonmember_probes',0)for z in rows),'off_subspace_probes':sum(z.get('off_subspace_probes',0)for z in rows),'mixed_height_exact_identities':heights,'offspan_all_zero_residue_adverse':offspan,'ambient_metric_covariances':ambient,'metric_gram_entry_checks':metric_entries,'wrong_metric_controls_detected':badmetric,'wrong_metric_accidental_invariance':badnorm,'case_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'seconds':time.monotonic()-t}
 (P/'receipt.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
 assert len(sigs)==12000 and len(pairs)==2000 and len(all_semantic)==16000
if __name__=='__main__':main()
