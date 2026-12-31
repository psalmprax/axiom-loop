"""Rigorous matched endpoint-memory bound for hierarchical binary CSS BCH codes."""
from pathlib import Path
from fractions import Fraction
from math import comb
from collections import Counter
import json,hashlib,sys
from bch_codes import canonical,digest,row_basis,in_span,dot
D=Path(__file__).parent;BASE=D.parent.parent;OUT=D/'output';S=10**80;N=10_000_000
CAMPAIGN='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def ceilfrac(x):return (x.numerator*S+x.denominator-1)//x.denominator
def dec(i):return f'{i//S}.{i%S:080d}'
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def tail(p,n,t):
 # Exact integer evaluation at outward-rounded input p/S. Binomial upper
 # tail monotone by common iid Uniform coupling. Round only upward.
 den=S**n;low=sum(comb(n,k)*p**k*(S-p)**(n-k)for k in range(t+1));num=den-low
 assert num==sum(comb(n,k)*p**k*(S-p)**(n-k)for k in range(t+1,n+1))
 return (num*S+den-1)//den
def verify_code(tag):
 p=OUT/f'{tag}-matrix.json';x=json.loads(p.read_bytes());H=[int(v,16)for v in x['H']];Xs=[int(v,16)for v in x['logical_X']];Zs=[int(v,16)for v in x['logical_Z']];n=x['n'];t=x['t'];k=x['k']
 assert len(row_basis(H))==len(H)==x['rank_H'] and k==n-2*len(H)
 assert all(not dot(a,b)for a in H for b in H+Xs+Zs)
 assert all(dot(a,b)==int(i==j)for i,a in enumerate(Xs)for j,b in enumerate(Zs))
 y=json.loads((OUT/f'{tag}-distance.json').read_bytes());w=sum(1<<j for j in y['witness_indices_zero_based'])
 assert y['passed'] and y['duplicate_syndromes']==0 and y['all_packed_syndromes_replayed']==y['entries']==sum(comb(n,i)for i in range(t+1))
 assert w.bit_count()==2*t+1 and all(not dot(h,w)for h in H) and not in_span(H,w)
 assert y['weight_histogram']==[comb(n,i)for i in range(t+1)]
 return {'tag':tag,'n':n,'k':k,'t':t,'distance':2*t+1,'matrix_sha256':sha(p),'distance_receipt_sha256':sha(OUT/f'{tag}-distance.json'),'table_sha256':sha(OUT/f'{tag}-table.bin'),'table_bytes':y['table_bytes'],'correctable_syndromes_verified':y['entries'],'distance_witness_zero_based':y['witness_indices_zero_based'],'distance_witness_outside_stabilizer':True,'H_weight_sum':sum(x['H_row_weights']),'H_weight_max':max(x['H_row_weights']),'logical_X_weight_sum':sum(x['logical_X_weights']),'logical_Z_weight_sum':sum(x['logical_Z_weights']),'logical_X_weight_max':max(x['logical_X_weights']),'logical_Z_weight_max':max(x['logical_Z_weights'])}
def model_source():
 sys.path.insert(0,str(BASE/'qos100k'/'qec'/'deps'));sys.path.insert(0,str(BASE/'qos100k'/'qec'))
 from graph_bound import make_circuit
 records=[]
 for basis in 'xz':
  c=make_circuit(basis,13);f=c.flattened();final=[x for x in f if x.name in ('M','MX')]
  assert len(final)==1;data={q.value for q in final[0].targets_copy()};assert len(data)==169
  counts={q:Counter()for q in data};ancilla_mr=0;cx=0
  for x in f:
   if x.name in ('X_ERROR','Z_ERROR'):
    assert x.gate_args_copy()==[.001]
    for q in x.targets_copy():
     if q.value in data:counts[q.value][x.name]+=1
   elif x.name=='MR':ancilla_mr+=len(x.targets_copy())
   elif x.name in ('CX','CNOT'):cx+=len(x.targets_copy())//2
  expected={'X_ERROR':13 if basis=='x'else 14,'Z_ERROR':14 if basis=='x'else 13}
  assert all(dict(v)==expected for v in counts.values()) and ancilla_mr==13*168
  records.append({'basis':basis,'source_circuit_sha256':hashlib.sha256(str(c).encode()).hexdigest(),'terminal_data_qubits':len(data),'each_terminal_data_wire_error_mechanisms':expected,'ancilla_measurements':ancilla_mr,'actual_surface_CX_gates_per_logical_duration':cx,'data_rounds':13,'final_readout_flip':True})
 return {'prior_graph_bound_source_sha256':sha(BASE/'qos100k'/'qec'/'graph_bound.py'),'prior_tiebound_receipt_sha256':sha(BASE/'qos-r2'/'qec'/'tiebound_receipt.json'),'records':records,'matched_noise':'13 independent data X and Z mechanisms p=1/1000 each round, terminal basis readout flip p=1/1000; intermediate syndrome outcomes have independent p=1/1000 flips, ignored/marginalized by endpoint decoder; ideal gates, reset, encoded prep; separate X/Z readouts'}
def profile(name,tags,codes,p0,baseline):
 q=ceilfrac(p0);n=k=1;xs=zs=xm=zm=1;cx=0;mxcheck=0;distance=1;levels=[]
 for tag in tags:
  a=codes[tag];p=q;q=tail(q,a['n'],a['t'])
  # Concatenate n lower-level blocks, encode each of k corresponding
  # logical lanes using an independent outer code. Check counts/ranks
  # and weight products follow disjoint support and paired logical bases.
  out_n=n*a['n'];out_k=k*a['k'];inner_checks=a['n']*(n-k);outer_checks=k*(a['n']-a['k']);assert inner_checks+outer_checks==out_n-out_k
  cx=a['n']*cx+a['H_weight_sum']*(xs+zs)
  mxcheck=max(mxcheck,a['H_weight_max']*max(xm,zm))
  xs*=a['logical_X_weight_sum'];zs*=a['logical_Z_weight_sum'];xm*=a['logical_X_weight_max'];zm*=a['logical_Z_weight_max'];n=out_n;k=out_k;distance*=a['distance']
  levels.append({'code':tag,'input_marginal_upper':rat(Fraction(p,S)),'output_marginal_upper':rat(Fraction(q,S)),'output_marginal_decimal':dec(q),'data_per_aggregate':n,'logical_per_aggregate':k,'independent_checks_per_aggregate':n-k,'inner_checks':inner_checks,'outer_checks':outer_checks,'naive_extraction_CX_per_aggregate_round':cx,'max_check_weight':mxcheck})
 tiles=(N+k-1)//k;capacity=tiles*k;data=tiles*n;anc=tiles*(n-k);phys=data+anc;joint=Fraction(2*N*q,S);full=Fraction(2*capacity*q,S)
 assert joint<baseline and full<Fraction(1,2000)
 return {'name':name,'tags':tags,'levels':levels,'logical_target':N,'tiles':tiles,'logical_capacity':capacity,'unused_logical_capacity':capacity-N,'physical_data':data,'modeled_syndrome_ancillas':anc,'modeled_data_and_syndrome_qubits':phys,'qubit_savings_vs_d13':337*N-phys,'physical_footprint_ratio_vs_d13':rat(Fraction(phys,337*N)),'per_logical_basis_failure_upper':rat(Fraction(q,S)),'both_basis_target_union_upper':rat(joint),'both_basis_full_capacity_union_upper':rat(full),'both_basis_target_union_decimal':dec(2*N*q),'both_basis_full_capacity_union_decimal':dec(2*capacity*q),'target_meets_0_05_percent':joint<Fraction(1,2000),'strict_lower_error_than_d13_bound':joint<baseline,'distance_product_lower_bound':distance,'naive_full_stabilizer_extraction_CX_per_round_all_tiles':tiles*cx,'naive_full_stabilizer_extraction_CX_for_13_rounds_all_tiles':13*tiles*cx,'max_check_weight':mxcheck,'max_logical_X_operator_weight':xm,'max_logical_Z_operator_weight':zm,'no_prep_cost_claim':True,'scope':'destructive final separate X/Z memory decode only; corresponding inner logical lane errors independent across distinct physical subblocks; no independence assumed between different output logical lanes; union bound covers all target lanes'}

def main():
 campaign=json.loads((D.parent/'campaign.json').read_bytes());assert campaign['problem_id']==CAMPAIGN
 b=campaign['problem']['inputs']['baseline']['10000000']['joint_memory_upper'];baseline=Fraction(b['numerator'],b['denominator'])
 p0=(1-Fraction(998,1000)**14)/2
 codes={p.name.replace('-matrix.json',''):verify_code(p.name.replace('-matrix.json',''))for p in sorted(OUT.glob('*-matrix.json'))}
 m=model_source();a=profile('mixed_bch_31_63_127_127',['n31-t2','n63-t3','n127-t4','n127-t3'],codes,p0,baseline);b=profile('steane_bch127_twice',['n7-t1','n127-t4','n127-t4'],codes,p0,baseline)
 native=[]
 for f in sorted(OUT.glob('mixed-10m-*.json')):
  x=json.loads(f.read_bytes());assert x['passed'] and x['physical_data_bits_sampled']==a['physical_data'] and x['target_logical_bits_read']==N and x['logical_capacity']==a['logical_capacity'];native.append(x)
 adverse=json.loads((OUT/'mixed-adverse-x.json').read_bytes());assert adverse['passed'] and adverse['target_logical_errors']>0
 negative=json.loads((OUT/'duplicate-column-negative.json').read_bytes());assert negative['passed']is False and negative['duplicates']>0
 rec={'passed':True,'problem_id':CAMPAIGN,'campaign_sha256':digest(campaign),'scope':'matched independent phenomenological 13-round separate basis destructive memory endpoint, not active repeated correction or arbitrary live-state memory; ideal state preparation/control/reset, final readout flips included; check weights/circuit timing not physical hardware evidence','baseline_d13_joint_upper':rat(baseline),'baseline_d13_modeled_physical':337*N,'matched_model_source':m,'effective_terminal_bit_error_exact':rat(p0),'effective_terminal_bit_error_upward_decimal':dec(ceilfrac(p0)),'rounding_scale':S,'code_certs':codes,'profiles':[a,b],'selected_profile':a['name'],'native_full_mixed_replays':native,'native_adverse_replay':adverse,'duplicate_column_negative_control':negative,'source_sha256':{name:sha(D/name)for name in ('bch_codes.py','bch_native.cpp','rate_bound.py')},'native_sampling_threshold_u64':p0.numerator*(1<<64)//p0.denominator,'native_sampling_note':'effective parity sampled by floor(p*2^64) threshold, difference <2^-64, exact proof uses rational p, not simulation','certificate_source':'custom exact BCH construction in this adapter; prior LOOP QOS R2 model source and baseline pinned, no upstream GTC algorithm claimed; independent APEDP source-audited field/distance/paired basis code certificates separately'}
 (OUT/'rate-bound-receipt.json').write_bytes(canonical(rec));print(json.dumps({k:v for k,v in rec.items()if k not in ('code_certs','native_full_mixed_replays')},indent=2))
if __name__=='__main__':main()
