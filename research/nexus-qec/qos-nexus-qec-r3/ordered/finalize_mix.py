"""Exact certificate of a heterogeneous packing proposal; no MILP optimality claim."""
from pathlib import Path
from fractions import Fraction
from math import comb,prod
import hashlib,json
from finalize_whole import canonical,digest,sha,rat,ratread,tail,S,TARGET,N,D,OUT,BASE,R2,dec,ceil
W=OUT/'mix'
PROFILES=[('a',21,['n127-t7','n511-t10'],201579),('b',20,['n127-t7','n511-t11'],181540),('c',1,['n511-t15','n511-t11','n31-t1'],1584093),('d',1,['n511-t15','n511-t12','n127-t1'],8032788)]
def main():
 campaign=json.loads((D.parent/'campaign.json').read_bytes());assert campaign['problem_id']=='c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339'
 comp=json.loads((W/'component-receipt.json').read_bytes());codes={x['tag']:x for x in comp['components']}
 p0=(1-Fraction(998,1000)**14)/2;rows=[];joint_scaled=0;data=cap=physical=target=total_cx=0;maxcheck_all=0;actual={'x':{'target':0,'data':0,'capacity':0,'errors':0,'padding_errors':0,'raw_errors':0},'z':{'target':0,'data':0,'capacity':0,'errors':0,'padding_errors':0,'raw_errors':0}}
 for label,tiles,seq,want in PROFILES:
  q=ceil(p0);n=k=1;xs=zs=xm=zm=1;cx=maxcheck=0;levels=[]
  for tag in seq:
   a=codes[tag];f=W/(tag+'-matrix.json');g=W/(tag+'-decoder.txt');assert sha(f)==a['matrix_sha256'] and sha(g)==a['decoder_sha256'];x=json.loads(f.read_bytes());p=q;q=tail(q,a['n'],a['t'])
   cx=a['n']*cx+sum(x['H_row_weights'])*(xs+zs);maxcheck=max(maxcheck,max(x['H_row_weights'])*max(xm,zm));xs*=sum(x['logical_X_weights']);zs*=sum(x['logical_Z_weights']);xm*=max(x['logical_X_weights']);zm*=max(x['logical_Z_weights']);n*=a['n'];k*=a['k']
   levels.append({'tag':tag,'input_whole_block_bad_upper':rat(Fraction(p,S)),'output_whole_block_bad_upper':rat(Fraction(q,S)),'data_product':n,'logical_product':k})
  c=tiles*k;d=tiles*n;phys=2*d-c;j=2*tiles*q;assert want<=c
  native=[]
  for b in 'xz':
   f=W/f'native-{label}-{b}.json';x=json.loads(f.read_bytes());assert x['passed'] and x['tiles']==tiles and x['data_samples']==d and x['logical_capacity']==c and x['target_read']==want
   assert [(z['n'],z['t'])for z in x['levels']]==[(codes[t]['n'],codes[t]['t'])for t in seq]
   for key,val in [('target',want),('data',d),('capacity',c),('errors',x['target_errors']),('padding_errors',x['padding_errors']),('raw_errors',x['raw_errors'])]:actual[b][key]+=val
   native.append({'receipt_sha256':sha(f),'result':x})
  rows.append({'label':label,'tiles':tiles,'sequence':seq,'levels':levels,'logical_capacity':c,'target_logical':want,'physical_data':d,'physical_with_ancillas':phys,'per_aggregate_block_basis_bad_upper':rat(Fraction(q,S)),'joint_upper':rat(Fraction(j,S)),'naive_extraction_CX_13_rounds':13*tiles*cx,'max_check_weight':maxcheck,'native_replays':native})
  joint_scaled+=j;target+=want;cap+=c;data+=d;physical+=phys;total_cx+=13*tiles*cx;maxcheck_all=max(maxcheck_all,maxcheck)
 assert target==N and cap==10000947 and physical==77834843 and Fraction(joint_scaled,S)<=TARGET
 assert all(x['errors']==x['padding_errors']==0 for x in actual.values())
 tests=json.loads((W/'native-tests.json').read_bytes());adverse=json.loads((W/'native-adverse.json').read_bytes());assert tests['passed'] and adverse['target_errors']>0
 rec={'passed':True,'problem_id':campaign['problem_id'],'campaign_sha256':digest(campaign),'r2_parent_receipt_sha256':sha(R2/'receipt.json'),'mix_screen_source_sha256':sha(D/'mix_screen.py'),'mix_screen_log_sha256':sha(D/'mix.log'),'component_receipt_sha256':sha(W/'component-receipt.json'),'profiles':rows,'logical_target':target,'logical_capacity':cap,'unused_capacity':cap-target,'physical_data':data,'modeled_syndrome_ancillas':data-cap,'modeled_data_and_syndrome_qubits':physical,'joint_target_and_full_padding_upper':rat(Fraction(joint_scaled,S)),'joint_upper_decimal':dec(joint_scaled),'target_upper':rat(TARGET),'target_admitted':True,'physical_savings_vs_r2':campaign['problem']['inputs']['baseline_physical']-physical,'native_aggregate_replays':actual,'naive_extraction_CX_13_rounds':total_cx,'max_check_weight':maxcheck_all,'native_sampled_decoder_controls':{'receipt_sha256':sha(W/'native-tests.json'),'result':tests},'adverse_replay':{'receipt_sha256':sha(W/'native-adverse.json'),'result':adverse},'whole_block_proof':'≤t child blocks with ANY axis error implies all corresponding logical lanes corrected, independent disjoint child blocks, monotone exact binomial tail. Union over distinct aggregate tiles and two bases, all padding included, no lane independence assumption.','source_sha256':{'prepare_mix.py':sha(D/'prepare_mix.py'),'replay.cpp':sha(D/'replay.cpp'),'r2_decode.cpp':sha(R2/'decode.cpp'),'finalize_mix.py':sha(D/'finalize_mix.py')},'scope':'existing R2 BCH catalog pure profile heterogeneous whole-tile packing; float MILP generated proposal, exact rational recurrence and native replay independently certify selected candidate. No global mixed packing optimality claim. Fixed-duration destructive endpoint only, not active correction or hardware.'}
 (W/'ordered-mix-receipt.json').write_bytes(canonical(rec));print(physical,data,cap,rec['joint_upper_decimal'],sha(W/'ordered-mix-receipt.json'),flush=True)
if __name__=='__main__':main()
