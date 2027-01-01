"""Scope-aware exact R3 admission; note percent target is 10^-13 probability."""
from campaign import D,R2,c,Ledger,sha,ROLES
from fractions import Fraction
import json

def load(p):return json.loads((D/p).read_text())
def ok(p):
 r=load(p)
 if r.get('passed') is not True:raise ValueError(f'not verified {p}')
 return r
def rat(x):
 if type(x)is str:return Fraction(x)
 if type(x)is dict:
  a,b=x.get('numerator'),x.get('denominator')
  if type(a) not in (str,int) or type(b) not in (str,int):raise ValueError('inexact rational')
  if type(a)is str and (not a.lstrip('-').isdigit() or not b.isdigit()):raise ValueError('inexact integer')
  return Fraction(int(a),int(b))
 raise ValueError('inexact rational')
def bind(a,b,key):assert a[key]==sha(D/b)
def metric(name,scope,physical,error,proof,native):
 assert type(physical)is int and physical>0 and 0<=error<=1 and type(proof)is bool
 return {'name':name,'scope':scope,'physical':physical,'joint_upper':str(error),'proof_verified':proof,'native_validation':native,'target_met':proof and error<=Fraction(1,10**13)}
def main():
 p=load('campaign.json');pid=p['problem_id'];claims=load('results/claims.json');assert claims['problem_id']==pid==c.content_id(p['problem']);base=p['problem']['inputs'];old=rat(base['baseline_joint_upper']);oldphys=base['baseline_physical'];assert rat(base['target_joint_upper'])==Fraction(1,10**13)
 results=[]
 for track in ('mixed','block'):
  r=ok(track+'/certificate.json');x=ok(track+'/receipt.json');assert x['problem_id']==pid;bind(x,track+'/certificate.json','certificate_sha256')
  a=ok('audit/'+track+'-independent.json');bind(a,track+'/certificate.json','producer_receipt_sha256');assert a['physical']==r['physical'] and rat(a['joint_upper'])==rat(r['joint_upper'])
  b=ok('audit/'+track+'-native-independent.json');bind(b,track+'/certificate.json','producer_certificate_sha256');bind(b,track+'/decode.cpp','producer_decoder_sha256')
  assert all(q['target_errors']==0 and q['padding_errors']==0 and q['target_read']==10000000 for q in x['native_replays'])
  assert rat(r['full_padded_upper'])<=Fraction(1,10**13)
  results.append(metric(track+'_heterogeneous','endpoint_ideal_prep_control',r['physical'],rat(r['joint_upper']),True,'two fresh 10M parity endpoint replays and independent alternate decoder'))
 r=ok('block/r2_refinement.json');a=ok('audit/r2-refinement-independent.json');bind(a,'block/r2_refinement.json','producer_receipt_sha256');assert r['physical']==oldphys==a['physical'] and rat(r['joint_upper'])==rat(a['joint_upper']);assert a['unchanged_R2_certificate_sha256']==sha(R2/'extended/certificate.json')
 results.append(metric('unchanged_r2_whole_block','endpoint_ideal_prep_control',oldphys,rat(r['joint_upper']),True,'unchanged R2 native decoder, mathematical proof refinement'))
 r=ok('block/mixed_refinement.json');a=ok('audit/mixed-refinement-independent.json');bind(a,'block/mixed_refinement.json','producer_receipt_sha256');assert r['physical']==a['physical'] and rat(r['joint_upper'])==rat(a['joint_upper'])
 results.append(metric('mixed_whole_block','endpoint_ideal_prep_control',r['physical'],rat(r['joint_upper']),True,'same mixed native and independent alternate replay, whole-block proof refinement'))
 g=ok('geometry/receipt.json');assert g['campaign_id']==pid;a=ok('audit/geometry-independent.json');bind(a,'geometry/matrices.json','producer_matrix_sha256');bind(a,'geometry/refined-tail.json','refined_tail_producer_sha256');results.append(metric('punctured_bch','endpoint_ideal_prep_control',a['physical'],rat(a['independent_exact_tail_joint_upper']),True,'independent CSS matrix/recurrence plus local decoder controls; no full 10M replay'))
 l=ok('lane/normalized-receipt.json');assert l['problem_id']==pid
 # This is a separate proof challenger retained even when dominated by the whole-block argument.
 la=ok('audit/lane-normalized-independent.json');bind(la,'lane/normalized-receipt.json','producer_receipt_sha256');assert rat(la['target_upper'])==rat(l['joint_selected_lane_upper']);proof=True
 results.append(metric('r2_lane_refinement','endpoint_ideal_prep_control',l['physical_footprint'],rat(l['joint_selected_lane_upper']),proof,'exact producer controls; independent audit if present'))
 s=ok('surface/receipt.json');assert s['campaign_id']==pid and s['cross_contract_replacement'] is False
 for x in s['rows']:
  error=x.get('joint_probability_exact_upper')
  physical=x.get('modeled_data_and_syndrome_qubits',x.get('modeled_physical_qubits'))
  if error is not None and physical is not None:results.append(metric('surface_d'+str(x['distance']),'separate_repeated_phenomenological_memory',physical,rat(error),True,'exact model; no new native shots'))
 circuit=ok('circuit/summary.json');assert circuit['campaign_id']==pid and circuit['target_met'] is False
 eligible=[x for x in results if x['scope']=='endpoint_ideal_prep_control' and x['target_met'] and x['physical']<=oldphys and rat(x['joint_upper'])<=old]
 def dominates(a,b):return a['physical']<=b['physical'] and rat(a['joint_upper'])<=rat(b['joint_upper']) and (a['physical']<b['physical'] or rat(a['joint_upper'])<rat(b['joint_upper']))
 frontier=[x for x in eligible if not any(dominates(y,x)for y in eligible)];low=min(frontier,key=lambda q:q['physical']);strong=min(frontier,key=lambda q:rat(q['joint_upper']));assert low['name']=='block_heterogeneous' and strong['name']=='mixed_whole_block'
 return p,claims,results,frontier,low,strong
if __name__=='__main__':
 p,claims,results,frontier,low,strong=main();print(json.dumps({'problem_id':p['problem_id'],'eligible_frontier':frontier,'resource_selected':low,'error_selected':strong,'other_scopes':results},indent=2))
