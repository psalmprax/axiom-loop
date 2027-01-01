"""Atomically record the independently scoped results in the actual NEXUS ledger."""
from admit import *
def main_seal():
 p,claims,results,frontier,low,strong=main();pid=p['problem_id']
 paths={
 'bch':['bch/output/bch-r2-receipt.json','bch/output/search-receipt.json','audit/bch-r2-independent.json'],
 'geometry':['geometry/receipt.json','geometry/certify.json','geometry/lane-transfer.json','geometry/search.json','audit/hybrid-independent.json','audit/lane-transfer-independent.json'],
 'lane':['lane/receipt.json','lane/native-hist.json','audit/lane-independent.json'],
 'surface':['surface/receipt.json','surface/final-high.json','surface/final-low.json','surface/shot-replay.json'],
 'circuit':['circuit/summary.json','circuit/bound-x13.json','circuit/bound-z13.json','circuit/decoder-x13.json','circuit/decoder-z13.json'],
 'audit':['audit/baseline-independent.json','audit/extended-independent.json','audit/extended-native-independent.json','audit/lane-independent.json','audit/bch-r2-independent.json','audit/hybrid-independent.json','audit/lane-transfer-independent.json'],
 'extended':['extended/receipt.json','extended/certificate.json','extended/native-tests.json','extended/native-x.json','extended/native-z.json','extended/native-adverse-x.json','audit/extended-independent.json','audit/extended-native-independent.json']}
 scopes={'bch':'fallback endpoint existing codes','geometry':'hybrid endpoint proof and geometry cost, not active extraction','lane':'same R1 exact decoder proof refinement','surface':'separate repeated phenomenological memory','circuit':'separate physical-location circuit graph bound; target not certified','audit':'independent source/semantic replay','extended':'new endpoint resource-selected certified BCH profile'}
 def evid(role):return {path:sha(D/path)for path in paths[role]}
 ids={};out=D/'results';base=claims['base']
 circuit=ok('circuit/summary.json');assert circuit['campaign_id']==pid and circuit['target_met'] is False
 # The full gate/noise study is never eligible for endpoint promotion.
 assert all(not ok('circuit/bound-'+b+'13.json')['one_basis_target_5e_minus_16_pass'] for b in 'xz')
 with Ledger(out/'campaign.sqlite')as l:
  for role in ROLES:
   q=claims['claims'][role];r=l.get_unit(q['unit_id']);payload={'problem_id':pid,'scope':scopes[role],'artifacts':evid(role)}
   if role=='extended':payload.update({'resource_selected':low,'minimum_error_selected':strong,'endpoint_frontier':frontier,'analytical_511_t15_correctable_patterns':str(ok('extended/certificate.json')['analytic_correctable_patterns_by_component'][0])})
   if r['state']=='done':
    eid=r['result_evidence'];old=json.loads(l.db.execute('select body from evidence where evidence_id=?',(eid,)).fetchone()[0]);assert old['payload']==payload;ids[role]=eid;continue
   parents=[base]+(list(ids.values())if role in ('audit','extended')else [])
   l.charge(q['unit_id'],role,q['fence'],'record-scoped-specialist-evidence',1);ids[role]=l.finish(q['unit_id'],role,q['fence'],payload,sources=parents)
  for role in ('bch','geometry','lane','extended'):
   l.verify_evidence(ids[role],'audit','pass',{'scope':scopes[role],'independent_artifacts':{k:v for k,v in evid(role).items()if k.startswith('audit/')}})
  tip=l.tip();audit=l.audit(anchor=tip);assert all(l.get_unit(i)['state']=='done'for i in range(len(ROLES)))
  result={'passed':True,'problem_id':pid,'ledger_tip':tip,'ledger_audit':audit,'units':ids,'actual_specialists':6,'coordinators':1,'target_joint_upper':'1/100000000','endpoint_frontier':frontier,'resource_selected':low,'minimum_error_selected':strong,'all_scoped_results':results,'circuit_target_met':False,'scope':'endpoint promotion only. Repeated phenomenological memory and independent full circuit fault model are separate.'}
 (out/'admission.json').write_bytes(c.canonical_bytes(result));return result
if __name__=='__main__':print(json.dumps(main_seal(),indent=2))
