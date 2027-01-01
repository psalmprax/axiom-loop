"""Fail-closed scoped QEC admission and hash-bound mutually exclusive custody."""
from campaign import D,R1,Ledger,c,sha,ROLES
from fractions import Fraction
import json

def load(p):return json.loads((D/p).read_text())
def ok(p):
 x=load(p)
 if x.get('passed') is not True:raise ValueError(f'not verified {p}')
 return x
def rat(x):
 if isinstance(x,str):return Fraction(x)
 if type(x) is dict and type(x.get('numerator')) is int and type(x.get('denominator')) is int:return Fraction(x['numerator'],x['denominator'])
 raise ValueError('inexact probability')
def bind(a,b,key):assert a[key]==sha(D/b)
def metric(name,scope,physical,error,proof,native):
 assert type(physical) is int and physical>0 and 0<=error<=1 and type(proof)is bool
 return {'name':name,'scope':scope,'physical':physical,'joint_upper':str(error),'proof_verified':proof,'native_validation':native,'target_met':proof and error<=Fraction(1,10**8)}

def main():
 p=load('campaign.json');pid=p['problem_id'];claims=load('results/claims.json');assert claims['problem_id']==pid==c.content_id(p['problem']);baseline=p['problem']['inputs'];old=rat(baseline['baseline_joint_upper']);oldphys=baseline['baseline_physical'];target=rat(baseline['target_joint_upper']);assert target==Fraction(1,10**8)
 results=[]
 extended=ok('extended/certificate.json');ex=ok('extended/receipt.json');assert ex['problem_id']==pid;bind(ex,'extended/certificate.json','certificate_sha256')
 audit=ok('audit/extended-independent.json');bind(audit,'extended/certificate.json','producer_receipt_sha256');row=audit['admission_rows'][0];assert row['physical']==extended['physical'] and rat(row['joint_upper'])==rat(extended['joint_upper'])
 enative=ok('audit/extended-native-independent.json');assert enative['problem_id']==pid;bind(enative,'extended/certificate.json','producer_certificate_sha256');bind(enative,'extended/decode.cpp','producer_decoder_source_sha256')
 for row in enative['native']: assert row['producer_raw_sha256']==sha(D/('extended/native-'+row['basis']+'.json')) and row['all_level_counts_match']
 for b in 'xz':
  x=ok('extended/native-'+b+'.json');assert x['data_samples']==extended['data'] and x['logical_capacity']==extended['allocated_logical'] and x['target_read']==extended['logical_target'] and x['target_errors']==0 and x['padding_errors']==0
 results.append(metric('extended_bch_511_511_63','endpoint_ideal_prep_control',extended['physical'],rat(extended['joint_upper']),True,'two fresh 10M endpoint replays'))
 lane=ok('lane/receipt.json');la=ok('audit/lane-independent.json');bind(la,'lane/receipt.json','producer_receipt_sha256');assert lane['physical_footprint']==oldphys and rat(lane['r1_joint_target_bound'])==old
 results.append(metric('unchanged_r1_lane_proof','endpoint_ideal_prep_control',oldphys,rat(lane['joint_actual_selected_lane_bound']),True,'native first-layer histogram; unchanged R1 endpoint replays'))
 bch=ok('bch/output/bch-r2-receipt.json');assert bch['problem_id']==pid
 ba=ok('audit/bch-r2-independent.json');bind(ba,'bch/output/bch-r2-receipt.json','producer_receipt_sha256')
 results.append(metric('prior_component_bch_search','endpoint_ideal_prep_control',bch['modeled_data_and_syndrome_qubits'],rat(bch['both_basis_target_union_upper']),True,'two fresh 10M endpoint replays'))
 geo=ok('audit/hybrid-independent.json');bind(geo,'geometry/search.json','source_raw_sha256')
 transfer=ok('audit/lane-transfer-independent.json');bind(transfer,'geometry/lane-transfer.json','producer_receipt_sha256');bind(transfer,'audit/lane-independent.json','independent_parent_lane_sha256')
 for q in transfer['admission_rows']:
  results.append(metric(q['label'],'endpoint_ideal_prep_control',q['physical'],rat(q['joint_upper']),True,'component verified; full padded upper; no new width replay'))
 for q in geo['admission_rows']:
  results.append(metric(q['label'],'endpoint_ideal_prep_control',q['physical'],rat(q['joint_upper']),True,'component verification; whole-width replay not claimed here'))
 surf=ok('surface/receipt.json');assert surf['campaign_id']==pid and not surf['cross_contract_replacement']
 for q in surf['rows']:
  results.append(metric('surface_d'+str(q['distance']),'separate_repeated_phenomenological_memory',q['modeled_data_and_syndrome_qubits'],rat(q['conservative_joint_upper']),True,'proof model, not matched endpoint or physical circuit'))
 def dominates(a,b):return a['scope']==b['scope'] and a['physical']<=b['physical'] and rat(a['joint_upper'])<=rat(b['joint_upper']) and (a['physical']<b['physical']or rat(a['joint_upper'])<rat(b['joint_upper']))
 eligible=[r for r in results if r['scope']=='endpoint_ideal_prep_control' and r['target_met'] and r['physical']<=oldphys and rat(r['joint_upper'])<=old]
 assert eligible
 frontier=[r for r in eligible if not any(dominates(q,r)for q in eligible)]
 low=min(frontier,key=lambda q:q['physical']);strong=min(frontier,key=lambda q:rat(q['joint_upper']));assert low['name']=='extended_bch_511_511_63' and strong['name']=='unchanged_r1_lane_proof'
 return p,claims,results,frontier,low,strong

if __name__=='__main__':
 p,claims,results,frontier,low,strong=main();print(json.dumps({'problem_id':p['problem_id'],'eligible_frontier':frontier,'resource_selected':low,'error_selected':strong,'other_scopes':results},indent=2))
