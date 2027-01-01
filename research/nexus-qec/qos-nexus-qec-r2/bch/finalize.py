"""Recompute selected search winner at tighter exact 10^80 scale, bind native replay."""
import json,hashlib,math
from pathlib import Path
from fractions import Fraction
from search import TAGS,CODES,tail,canonical,digest,sha,rat,ceilfrac,dec,N,TARGET
D=Path(__file__).parent;BASE=D.parent.parent;OUT=D/'output';R1=BASE/'qos-nexus-qec'/'rate-bound'/'output';S=10**80
def ratread(x):return Fraction(x['numerator'],x['denominator'])
def main():
 campaign=json.loads((D.parent/'campaign.json').read_bytes());assert campaign['problem_id']=='8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756'
 inputs=campaign['problem']['inputs'];assert ratread(inputs['target_joint_upper'])==TARGET and inputs['width']==N
 search=json.loads((OUT/'search-receipt.json').read_bytes());sel=search['best_minimum_certified_whole_tile_physical'];seq=sel['sequence'];assert search['evaluated_orderings']==137256
 p0=(1-Fraction(998,1000)**14)/2;q=ceilfrac(p0,S);rows=[];n=k=1;xs=zs=xm=zm=1;cx=0;mxcheck=0;dist=1
 codes={name:x for name,x in zip(TAGS,CODES)}
 for tag in seq:
  a=codes[tag];p=q;q=tail(p,a['n'],a['t'],S)
  # Independently direct exact positive tail sum, not complement recurrence.
  den=S**a['n'];num=sum(math.comb(a['n'],j)*p**j*(S-p)**(a['n']-j)for j in range(a['t']+1,a['n']+1));assert q==(num*S+den-1)//den
  n*=a['n'];k*=a['k'];cx=a['n']*cx+a['H_weight_sum']*(xs+zs);mxcheck=max(mxcheck,a['H_weight_max']*max(xm,zm));xs*=a['logical_X_weight_sum'];zs*=a['logical_Z_weight_sum'];xm*=a['logical_X_weight_max'];zm*=a['logical_Z_weight_max'];dist*=a['distance']
  rows.append({'code':tag,'input_marginal_upper':rat(Fraction(p,S)),'output_marginal_upper':rat(Fraction(q,S)),'output_marginal_decimal':dec(q,S),'data_per_aggregate':n,'logical_per_aggregate':k,'independent_checks_per_aggregate':n-k,'direct_tail_sum_equals_complement_recurrence':True,'naive_extraction_CX_per_aggregate_round':cx,'max_check_weight':mxcheck})
 tiles=(N+k-1)//k;cap=k*tiles;data=n*tiles;anc=(n-k)*tiles;physical=data+anc;joint=Fraction(2*N*q,S);padded=Fraction(2*cap*q,S)
 assert (n,k,tiles,cap,data,anc,physical)==tuple(sel[x]for x in ('n','k','tiles','capacity','physical_data','syndrome_ancilla','physical_total'))
 assert joint<=padded<=TARGET and joint<=Fraction(sel['target_joint_scaled'],search['search_scale'])
 codes_used={}
 for tag in dict.fromkeys(seq):
  c=codes[tag]
  for fn,key in [(f'{tag}-matrix.json','matrix_sha256'),(f'{tag}-distance.json','distance_receipt_sha256'),(f'{tag}-table.bin','table_sha256')]:assert sha(R1/fn)==c[key]
  codes_used[tag]=c
 native=[]
 for basis in 'xz':
  f=OUT/f'replay-{basis}.json';x=json.loads(f.read_bytes());assert x['passed'] and x['basis']==basis and x['physical_data_bits_sampled']==data and x['target_logical_bits_read']==N and x['logical_capacity']==cap and x['tiles']==tiles and x['target_logical_errors']==0
  assert [f'n{z["n"]}-t{z["t"]}'for z in x['levels']]==seq
  native.append({'receipt_sha256':sha(f),'result':x})
 adv=json.loads((OUT/'replay-adverse-x.json').read_bytes());assert adv['target_logical_errors']>0
 parent=json.loads((R1/'rate-bound-receipt.json').read_bytes());baseline=ratread(inputs['baseline_joint_upper']);assert baseline==ratread(parent['profiles'][0]['both_basis_target_union_upper']) and inputs['baseline_physical']==parent['profiles'][0]['modeled_data_and_syndrome_qubits']
 rec={'passed':True,'problem_id':campaign['problem_id'],'campaign_sha256':digest(campaign),'parent_problem_id':inputs['previous_problem_id'],'parent_sealed_receipt_sha256':sha(R1/'rate-bound-receipt.json'),'parent_custody_tip':inputs['previous_custody_tip'],'search_receipt_sha256':sha(OUT/'search-receipt.json'),'evaluated_orderings':search['evaluated_orderings'],'selected_profile':seq,'exact_rounding_scale':S,'target_joint_upper':rat(TARGET),'effective_terminal_error_exact':rat(p0),'levels':rows,'logical_target':N,'tiles':tiles,'logical_capacity':cap,'unused_logical_capacity':cap-N,'physical_data':data,'modeled_syndrome_ancillas':anc,'modeled_data_and_syndrome_qubits':physical,'per_logical_basis_failure_upper':rat(Fraction(q,S)),'both_basis_target_union_upper':rat(joint),'both_basis_full_capacity_union_upper':rat(padded),'both_basis_target_union_decimal':dec(2*N*q,S),'both_basis_full_capacity_union_decimal':dec(2*cap*q,S),'target_admitted':True,'full_capacity_admitted':True,'distance_product_lower_bound':dist,'naive_full_stabilizer_extraction_CX_for_13_rounds_all_tiles':cx*tiles*13,'max_check_weight':mxcheck,'max_logical_X_operator_weight':xm,'max_logical_Z_operator_weight':zm,'r1_baseline_joint_upper':rat(baseline),'r1_baseline_physical':inputs['baseline_physical'],'r1_error_bound_reduction_factor':rat(baseline/joint),'r1_extra_physical_qubits':physical-inputs['baseline_physical'],'d13_modeled_physical':parent['baseline_d13_modeled_physical'],'d13_joint_upper':parent['baseline_d13_joint_upper'],'matched_model_source':parent['matched_model_source'],'code_certs':codes_used,'native_replays':native,'adverse_replay':{'receipt_sha256':sha(OUT/'replay-adverse-x.json'),'result':adv},'source_sha256':{'search.py':sha(D/'search.py'),'replay.cpp':sha(D/'replay.cpp'),'native_r1_bch_native.cpp':sha(R1.parent/'bch_native.cpp'),'finalize.py':sha(D/'finalize.py')},'scope':'fixed-duration destructive separate X/Z endpoint memory, same 13 data rounds and final noisy readout, ignored/marginalized intermediate noisy syndrome reads. Independently exact tails, target and padded joint union, no independence assumption across logical lanes. Whole-tile minimum certified physical among all homogeneous seven-code ordered profiles length<=6. No active live-state correction, hardware, physical gate noise or universal optimality claim.'}
 (OUT/'bch-r2-receipt.json').write_bytes(canonical(rec));print(json.dumps({k:v for k,v in rec.items()if k not in ('levels','code_certs','matched_model_source','native_replays','adverse_replay')},indent=2))
if __name__=='__main__':main()
