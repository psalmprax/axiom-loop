"""Record mutually exclusive specialist evidence custody using the actual pinned NEXUS ledger."""
from admit import *
def main_seal():
 p,claims,results,frontier,low,strong=main();pid=p['problem_id']
 paths={
 'ordered':['ordered/receipt.json','ordered/certificate.json','ordered/homogeneous-proof.json','audit/ordered-independent.json','audit/ordered-native-independent.json'],
 'geometry':['geometry/receipt.json','geometry/large_matrix.json','geometry/validate.json'],
 'erasure':['erasure/receipt.json','erasure/bound.json','erasure/native-controls.json','erasure/native-x.json','erasure/native-z.json','audit/erasure-bound-independent.json','audit/erasure-native-independent.json'],
 'surface':['surface/receipt.json'],
 'circuit':['circuit/summary.json'],
 'audit':['audit/manifest.json','audit/baseline-independent.json','audit/ordered-independent.json','audit/ordered-native-independent.json','audit/erasure-bound-independent.json','audit/erasure-native-independent.json','audit/flagpack-independent.json','audit/flagpack-native-independent.json','audit/erasure-independent-controls.json'],
 'flagpack':['flagpack/receipt.json','flagpack/certificate.json','flagpack/native-x.json','flagpack/native-z.json','flagpack/native-adverse-x.json','flagpack/native-controls.json','audit/flagpack-independent.json','audit/flagpack-native-independent.json']}
 scopes={'ordered':'hard-decision endpoint fallback independently audited','geometry':'nonprimitive CSS endpoint producer proof/local decoder, not promoted','erasure':'same R3 endpoint footprint, observed erasure-aware decode','surface':'separate repeated phenomenological memory','circuit':'separate physical-location circuit graph bound; target not certified','audit':'independent source/semantic replay','flagpack':'lower-footprint endpoint profile and scoped Pareto admission'}
 def evid(role):return {path:sha(D/path)for path in paths[role]}
 ids={};out=D/'results';base=claims['base']
 assert ok('circuit/summary.json')['target_admitted'] is False
 with Ledger(out/'campaign.sqlite')as l:
  for role in ROLES:
   q=claims['claims'][role];r=l.get_unit(q['unit_id']);payload={'problem_id':pid,'scope':scopes[role],'artifacts':evid(role)}
   if role=='flagpack':payload.update({'resource_selected':low,'minimum_error_selected':strong,'endpoint_frontier':frontier,'analytical_weight17_inner_supports':str(ok('erasure/bound.json')['rows'][0]['analytic_weight_t2_subsets'])})
   if r['state']=='done':
    eid=r['result_evidence'];old=json.loads(l.db.execute('select body from evidence where evidence_id=?',(eid,)).fetchone()[0]);assert old['payload']==payload;ids[role]=eid;continue
   parents=[base]+(list(ids.values())if role in ('audit','flagpack')else [])
   l.charge(q['unit_id'],role,q['fence'],'record-scoped-specialist-evidence',1);ids[role]=l.finish(q['unit_id'],role,q['fence'],payload,sources=parents)
  for role in ('ordered','erasure','flagpack'):
   l.verify_evidence(ids[role],'audit','pass',{'scope':scopes[role],'independent_artifacts':{k:v for k,v in evid(role).items()if k.startswith('audit/')}})
  tip=l.tip();audit=l.audit(anchor=tip);assert all(l.get_unit(i)['state']=='done'for i in range(len(ROLES)))
  result={'passed':True,'problem_id':pid,'ledger_tip':tip,'ledger_audit':audit,'units':ids,'actual_specialists':6,'coordinators':1,'target_joint_upper':'1/100000000000000000000000','endpoint_frontier':frontier,'resource_selected':low,'minimum_error_selected':strong,'all_scoped_results':results,'circuit_target_met':False,'scope':'endpoint promotion only. Repeated phenomenological memory and independent full circuit fault model are separate.'}
 (out/'admission.json').write_bytes(c.canonical_bytes(result));return result
if __name__=='__main__':print(json.dumps(main_seal(),indent=2))
