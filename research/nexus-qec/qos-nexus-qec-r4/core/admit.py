"""Scope-aware exact R4 admission: endpoint target probability 1e-23."""
from campaign import D,R3,c,Ledger,sha,ROLES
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
  if type(a)is str and (not a.lstrip('-').isdigit() or not str(b).isdigit()):raise ValueError('inexact integer')
  return Fraction(int(a),int(b))
 raise ValueError('inexact rational')
def bind(a,b,key):assert a[key]==sha(D/b)
def metric(name,scope,physical,error,proof,native):
 assert type(physical)is int and physical>0 and 0<=error<=1 and type(proof)is bool
 return {'name':name,'scope':scope,'physical':physical,'joint_upper':str(error),'proof_verified':proof,'native_validation':native,'target_met':proof and error<=Fraction(1,10**23)}
def main():
 p=load('campaign.json');pid=p['problem_id'];claims=load('results/claims.json');assert claims['problem_id']==pid==c.content_id(p['problem']);base=p['problem']['inputs'];old=rat(base['baseline_joint_upper']);oldphys=base['baseline_physical'];assert rat(base['target_joint_upper'])==Fraction(1,10**23)
 results=[]
 a=ok('erasure/bound.json');x=ok('erasure/receipt.json');assert x['problem_id']==pid;bind(x,'erasure/bound.json','proof_sha256');b=ok('audit/erasure-bound-independent.json');bind(b,'erasure/bound.json','producer_receipt_sha256');assert a['physical_footprint']==b['physical']==oldphys and rat(a['joint_upper'])==rat(b['joint_upper']);n=ok('audit/erasure-native-independent.json');bind(n,'erasure/bound.json','producer_certificate_sha256');bind(n,'erasure/erasure.cpp','producer_decoder_source_sha256');bind(n,'audit/erasure-bound-independent.json','independent_mathematical_receipt_sha256');assert all(r['target_errors']==0 and r['padding_errors']==0 and r['target_read']==10000000 and r['actual_inner_reject_flags']>0 for r in x['native_replays'])
 results.append(metric('r3_profile_outer_erasure_decoder','endpoint_ideal_prep_control',oldphys,rat(a['joint_upper']),True,'two fresh 10M parity endpoint replays + independent alternate algebraic decoder'))
 r=ok('flagpack/certificate.json');x=ok('flagpack/receipt.json');assert x['problem_id']==pid;bind(x,'flagpack/certificate.json','certificate_sha256');bind(r,'erasure/bound.json','erasure_parent_bound_sha256');bind(r,'erasure/bound.py','bound_formula_sha256');b=ok('audit/flagpack-independent.json');bind(b,'flagpack/certificate.json','producer_receipt_sha256');bind(b,'audit/erasure-bound-independent.json','independent_parent_bound_sha256');assert b['physical']==r['physical'] and rat(b['joint_upper'])==rat(r['joint_upper']);n=ok('audit/flagpack-native-independent.json');bind(n,'flagpack/certificate.json','producer_certificate_sha256');bind(n,'flagpack/erasure.cpp','producer_decoder_source_sha256');bind(n,'audit/flagpack-independent.json','independent_mathematical_receipt_sha256');assert all(z['target_errors']==0 and z['padding_errors']==0 and z['target_read']==10000000 for z in x['native_replays']);assert rat(r['full_padded_upper'])<=Fraction(1,10**23)
 results.append(metric('flagpack_511_2047_t28','endpoint_ideal_prep_control',r['physical'],rat(r['joint_upper']),True,'two fresh 10M parity endpoint replays + independent alternate algebraic decoder'))
 o=ok('ordered/certificate.json');b=ok('audit/ordered-independent.json');bind(b,'ordered/certificate.json','producer_receipt_sha256');n=ok('audit/ordered-native-independent.json');bind(n,'ordered/certificate.json','producer_certificate_sha256');results.append(metric('hard_decision_ordered_fallback','endpoint_ideal_prep_control',b['physical'],rat(b['joint_upper']),True,'independent native replay'))
 assert ok('geometry/receipt.json')['campaign_id']==pid
 assert ok('surface/receipt.json')['chosen']==39
 circuit=ok('circuit/summary.json');assert circuit['campaign_id']==pid and circuit['target_admitted'] is False
 eligible=[x for x in results if x['scope']=='endpoint_ideal_prep_control' and x['target_met'] and x['physical']<=oldphys and rat(x['joint_upper'])<=old]
 def dominates(a,b):return a['physical']<=b['physical'] and rat(a['joint_upper'])<=rat(b['joint_upper']) and (a['physical']<b['physical'] or rat(a['joint_upper'])<rat(b['joint_upper']))
 frontier=[x for x in eligible if not any(dominates(y,x)for y in eligible)];low=min(frontier,key=lambda q:q['physical']);strong=min(frontier,key=lambda q:rat(q['joint_upper']));assert low['name']=='flagpack_511_2047_t28' and strong['name']=='r3_profile_outer_erasure_decoder'
 return p,claims,results,frontier,low,strong
if __name__=='__main__':
 p,claims,results,frontier,low,strong=main();print(json.dumps({'problem_id':p['problem_id'],'eligible_frontier':frontier,'resource_selected':low,'error_selected':strong,'other_scopes':results},indent=2))
