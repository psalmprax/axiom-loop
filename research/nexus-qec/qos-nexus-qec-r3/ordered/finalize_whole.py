"""Seal exact whole-block homogeneous catalog candidate and native evidence."""
from pathlib import Path
from fractions import Fraction
from math import comb,prod
import json,hashlib
D=Path(__file__).parent;BASE=D.parent.parent;OUT=D/'output';W=OUT/'whole';R2=BASE/'qos-nexus-qec-r2'/'extended';N=10_000_000;S=10**100;TARGET=Fraction(1,10**13)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rat(x):return {'type':'rational','numerator':x.numerator,'denominator':x.denominator}
def ratread(x):return Fraction(x['numerator'],x['denominator'])
def ceil(x):return (x.numerator*S+x.denominator-1)//x.denominator
def dec(i):return f'{i//S}.{i%S:0100d}'
def tail(p,n,t):
 den=S**n;low=sum(comb(n,j)*p**j*(S-p)**(n-j)for j in range(t+1));num=den-low
 assert num==sum(comb(n,j)*p**j*(S-p)**(n-j)for j in range(t+1,n+1))
 return (num*S+den-1)//den
def main():
 campaign=json.loads((D.parent/'campaign.json').read_bytes());assert campaign['problem_id']=='c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339'
 search=json.loads((OUT/'search-whole-block.json').read_bytes());sel=search['results'][0]['target_and_capacity_min_physical'];assert search['results'][0]['minimum_physical_proved_against_lower_bounds']
 seq=[(m,t,n,k)for m,t,n,k in sel['sequence']];comp=json.loads((W/'component-receipt.json').read_bytes());assert [(x['m'],x['t'],x['n'],x['k'])for x in comp['components']]==seq
 p0=(1-Fraction(998,1000)**14)/2;q=ceil(p0);n=k=1;rows=[];xs=zs=xm=zm=1;cx=maxcheck=0
 for a in comp['components']:
  tag=a['tag'];f=W/(tag+'-matrix.json');g=W/(tag+'-decoder.txt');assert sha(f)==a['matrix_sha256'] and sha(g)==a['decoder_sha256'];x=json.loads(f.read_bytes());p=q;q=tail(q,a['n'],a['t'])
  cx=a['n']*cx+sum(x['H_row_weights'])*(xs+zs);maxcheck=max(maxcheck,max(x['H_row_weights'])*max(xm,zm));xs*=sum(x['logical_X_weights']);zs*=sum(x['logical_Z_weights']);xm*=max(x['logical_X_weights']);zm*=max(x['logical_Z_weights']);n*=a['n'];k*=a['k']
  rows.append({'tag':tag,'n':a['n'],'k':a['k'],'t':a['t'],'input_whole_block_bad_upper':rat(Fraction(p,S)),'output_whole_block_bad_upper':rat(Fraction(q,S)),'data_product':n,'logical_product':k,'independent_checks':n-k,'correctable_patterns_analytically_covered':str(sum(comb(a['n'],i)for i in range(a['t']+1)))})
 tiles=(N+k-1)//k;cap=k*tiles;data=n*tiles;anc=data-cap;physical=data+anc;joint=Fraction(2*tiles*q,S)
 assert (n,k,tiles,cap,physical)==tuple(sel[x]for x in ('n','k','tiles','capacity','physical')) and joint<=TARGET
 native=[]
 for basis in 'xz':
  f=W/f'native-{basis}.json';x=json.loads(f.read_bytes());assert x['passed'] and x['basis']==basis and x['tiles']==tiles and x['data_samples']==data and x['logical_capacity']==cap and x['target_read']==N and x['target_errors']==x['padding_errors']==0
  assert [(r['n'],r['k'],r['t'])for r in x['levels']]==[(a,b,t)for m,t,a,b in seq];native.append({'receipt_sha256':sha(f),'result':x})
 adv=json.loads((W/'native-adverse.json').read_bytes());assert adv['target_errors']>0
 tests=json.loads((W/'native-tests.json').read_bytes());assert tests['passed']
 prev=json.loads((R2/'certificate.json').read_bytes());prior_whole=ratread(prev['joint_upper'])*prev['tiles']/N
 rec={'passed':True,'problem_id':campaign['problem_id'],'campaign_sha256':digest(campaign),'r2_parent_receipt_sha256':sha(R2/'receipt.json'),'r2_parent_certificate_sha256':sha(R2/'certificate.json'),'search_receipt_sha256':sha(OUT/'search-whole-block.json'),'component_receipt_sha256':sha(W/'component-receipt.json'),'selected_sequence':seq,'levels':rows,'rounding_scale':S,'effective_terminal_error_exact':rat(p0),'logical_target':N,'tiles':tiles,'logical_capacity':cap,'unused_capacity':cap-N,'physical_data':data,'modeled_syndrome_ancillas':anc,'modeled_data_and_syndrome_qubits':physical,'per_aggregate_block_basis_bad_upper':rat(Fraction(q,S)),'joint_target_and_full_padding_upper':rat(joint),'joint_upper_decimal':dec(2*tiles*q),'target_upper':rat(TARGET),'target_admitted':True,'physical_savings_vs_r2':campaign['problem']['inputs']['baseline_physical']-physical,'revised_r2_whole_block_joint_upper':rat(prior_whole),'tradeoff':'selected has lower physical count and meets required target but revised R2 whole-block bound is smaller; no claim it dominates revised R2 in both metrics','whole_block_proof':'Inductively, partition physical wires into disjoint child blocks. E_i means any logical output bit wrong in child block i in the chosen basis. E_i independent over disjoint child blocks and probability <=q. If at most t child blocks are bad, each corresponding logical lane has at most t wrong inputs; every BCH bounded-distance decoder corrects, so ALL new logical lanes are right. Thus parent ANY error <= monotone Binomial(n,q) tail >t, even with arbitrary correlations among lanes inside child blocks. Union over aggregate tiles and two bases, no independence assumed between bases or output lanes; every padding lane included. Exact outward rounding.','distance_product_lower':prod(a['distance_lower']for a in comp['components']),'naive_extraction_CX_for_13_rounds':13*tiles*cx,'max_check_weight':maxcheck,'native_replays':native,'adverse_replay':{'receipt_sha256':sha(W/'native-adverse.json'),'result':adv},'native_sampled_decoder_controls':{'receipt_sha256':sha(W/'native-tests.json'),'result':tests},'source_sha256':{'search_whole.py':sha(D/'search_whole.py'),'prepare_whole.py':sha(D/'prepare_whole.py'),'replay.cpp':sha(D/'replay.cpp'),'r2_decode.cpp':sha(R2/'decode.cpp'),'finalize_whole.py':sha(D/'finalize_whole.py')},'scope':'same fixed-duration destructive endpoint memory with 13 independent data-noise windows and terminal readout, ignored intermediate syndrome reads, ideal prep/control/reset. Existing R2 catalog only, exact homogeneous minimum footprint under baseline cap and whole-block upper; not live correction, hardware, circuit noise or unrestricted code optimality.'}
 (W/'ordered-whole-receipt.json').write_bytes(canonical(rec));print(rec['modeled_data_and_syndrome_qubits'],rec['joint_upper_decimal'],sha(W/'ordered-whole-receipt.json'))
if __name__=='__main__':main()
