"""Record mutually exclusive specialist evidence custody using the actual pinned NEXUS ledger."""
from admit import *
def main_seal():
 p,claims,results,frontier,low,strong=main();pid=p['problem_id']
 paths={
 'ordered':['ordered/output/search-exact.json','ordered/output/search-whole-block.json','ordered/output/whole/ordered-whole-receipt.json'],
 'geometry':['geometry/receipt.json','geometry/matrices.json','geometry/refined-tail.json','geometry/decoder.json','audit/geometry-independent.json'],
 'lane':['lane/receipt.json','lane/normalized-receipt.json','lane/native-control.json','audit/lane-independent.json','audit/lane-normalized-independent.json'],
 'surface':['surface/receipt.json','surface/tests.log'],
 'circuit':['circuit/summary.json','circuit/tests.log'],
 'audit':['audit/baseline-independent.json','audit/block-independent.json','audit/block-native-independent.json','audit/mixed-independent.json','audit/mixed-native-independent.json','audit/r2-refinement-independent.json','audit/mixed-refinement-independent.json','audit/geometry-independent.json','audit/lane-independent.json','audit/lane-normalized-independent.json'],
 'mixed':['mixed/receipt.json','mixed/certificate.json','mixed/native-x.json','mixed/native-z.json','block/receipt.json','block/certificate.json','block/native-x.json','block/native-z.json','block/native-adverse-x.json','block/r2_refinement.json','block/mixed_refinement.json','audit/block-independent.json','audit/block-native-independent.json','audit/mixed-independent.json','audit/mixed-native-independent.json','audit/r2-refinement-independent.json','audit/mixed-refinement-independent.json']}
 scopes={'ordered':'old catalog exact search and native alternatives, producer validation','geometry':'punctured CSS endpoint proof/local decoder, not active extraction','lane':'same R2 per-lane proof refinement','surface':'separate repeated phenomenological memory','circuit':'separate physical-location circuit graph bound; target not certified','audit':'independent source/semantic replay','mixed':'heterogeneous endpoint resource and error-selected designs, whole-block proofs'}
 def evid(role):return {path:sha(D/path)for path in paths[role]}
 ids={};out=D/'results';base=claims['base']
 assert ok('circuit/summary.json')['target_met'] is False
 with Ledger(out/'campaign.sqlite')as l:
  for role in ROLES:
   q=claims['claims'][role];r=l.get_unit(q['unit_id']);payload={'problem_id':pid,'scope':scopes[role],'artifacts':evid(role)}
   if role=='mixed':payload.update({'resource_selected':low,'minimum_error_selected':strong,'endpoint_frontier':frontier,'analytical_2047_t31_correctable_patterns':str(ok('block/certificate.json')['analytic_correctable_patterns']['n2047-t31'])})
   if r['state']=='done':
    eid=r['result_evidence'];old=json.loads(l.db.execute('select body from evidence where evidence_id=?',(eid,)).fetchone()[0]);assert old['payload']==payload;ids[role]=eid;continue
   parents=[base]+(list(ids.values())if role in ('audit','mixed')else [])
   l.charge(q['unit_id'],role,q['fence'],'record-scoped-specialist-evidence',1);ids[role]=l.finish(q['unit_id'],role,q['fence'],payload,sources=parents)
  for role in ('geometry','lane','mixed'):
   l.verify_evidence(ids[role],'audit','pass',{'scope':scopes[role],'independent_artifacts':{k:v for k,v in evid(role).items()if k.startswith('audit/')}})
  tip=l.tip();audit=l.audit(anchor=tip);assert all(l.get_unit(i)['state']=='done'for i in range(len(ROLES)))
  result={'passed':True,'problem_id':pid,'ledger_tip':tip,'ledger_audit':audit,'units':ids,'actual_specialists':6,'coordinators':1,'target_joint_upper':'1/10000000000000','endpoint_frontier':frontier,'resource_selected':low,'minimum_error_selected':strong,'all_scoped_results':results,'circuit_target_met':False,'scope':'endpoint promotion only. Repeated phenomenological memory and independent full circuit fault model are separate.'}
 (out/'admission.json').write_bytes(c.canonical_bytes(result));return result
if __name__=='__main__':print(json.dumps(main_seal(),indent=2))
