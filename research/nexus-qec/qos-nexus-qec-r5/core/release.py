"""Seal actual R5 evidence under exact scope-specific NEXUS ledger roles."""
from campaign import D,ROOT,c,Ledger,ROLES,sha
from fractions import Fraction
import json,sys

def load(p):return json.loads((D/p).read_text())
def req(x,msg):
 if not x:raise ValueError(msg)

def rat(q):
 return Fraction(int(q['numerator']),int(q['denominator']))if isinstance(q,dict)else Fraction(q)
def metric(s):return {'probability':str(s),'probability_display':format(float(s),'.16g'),'percent_display':format(float(s*100),'.16g')}

def check_manifest(base,manifest):
 for name,digest in manifest.items():
  p=(D/base/name).resolve();req(p.is_relative_to((D/base).resolve())and p.is_file(),'unsafe or missing manifest artifact');req(sha(p)==digest,'manifest digest mismatch '+str(p))

def main():
 p=load('campaign.json');pid=p['problem_id'];claims=load('results/claims.json');req(pid==c.content_id(p['problem'])==claims['problem_id'],'campaign mismatch')
 by_role={'geometry':['geometry/receipt.json','toric-proof/receipt.json'],'decoder':['decoder/receipt.json','decoder-cache/receipt.json'],'composition':['composition/receipt.json','composition/optimized/receipt.json','composition/optimized/certificate.json','composition/optimized/refined-certificate.json'],'certificate':['certificate/summary.json','certificate/independent-optimized.json','certificate/independent-injections.json'],'extraction':['extraction/receipt.json','gate/receipt.json','gate-posterior/receipt.json'],'audit':['audit/prior-graph-independent.json','audit/geometry-independent.json','audit/transfer-independent.json','audit/composition-independent.json','audit/composition-optimized-independent.json','audit/composition-refined-independent.json','audit/stress.json','audit/extraction-independent.json','audit/optimized-d13-independent.json','audit/normalization-independent.json','audit/joint-independent.json','audit/manifest.json','joint-audit/receipt.json','joint-audit/budget-audit.json'],'core':['core/budget.json','core/common_mode.json','core/coverage.json','core/joint.json','core/joint_posterior.json']}
 # Allow separately documented extensions to remain unavailable; primary six are required.
 required=['geometry/receipt.json','decoder/receipt.json','composition/receipt.json','certificate/summary.json','extraction/receipt.json','audit/transfer-independent.json','core/joint.json','core/joint_posterior.json','gate/receipt.json','gate-posterior/receipt.json','joint-audit/receipt.json','audit/composition-refined-independent.json']
 for q in required:req((D/q).is_file(),'missing '+q)
 for role,paths in by_role.items():
  for file in paths:
   if (D/file).is_file():
    z=load(file);req(not isinstance(z,dict) or z.get('campaign_id',z.get('problem_id',pid))==pid,'candidate campaign mismatch '+file)
 s=load('certificate/summary.json');req(s['passed'] and s['target_admitted']==False,'producer scope');check_manifest('certificate',s['manifest'])
 au=load('audit/manifest.json');check_manifest('audit',au['files']);
 e=load('extraction/receipt.json');req(e['passed'],'extraction');check_manifest('extraction',e['files'])
 g=load('gate/receipt.json');req(g['passed'] and g['extraction_receipt_sha256']==sha(D/'extraction/receipt.json'),'gate extraction binding')
 if 'files' in g:check_manifest('gate',g['files'])
 geom=load('geometry/receipt.json');req(geom['passed'],'geometry');
 geo=geom.get('local_source_hashes',{});check_manifest('geometry',geo)
 comp=load('composition/optimized/receipt.json');check_manifest('composition/optimized',comp['files']);req(not comp['actual_active_ftqc_target_certified'],'outer cannot cross scope')
 joint=load('core/joint.json');post=load('core/joint_posterior.json');req(joint['passed'] and post['passed'],'integrated panel incomplete');a=load('joint-audit/receipt.json');req(a['passed'] and a['joint_receipt_sha256']==sha(D/'core/joint.json'),'independent integration audit')
 cr=load('composition/optimized/refined-certificate.json');ca=load('audit/composition-refined-independent.json');req(cr['passed'] and ca['passed'] and ca['producer_receipt_sha256']==sha(D/'composition/optimized/refined-certificate.json'),'refined audit binding')
 du=rat(cr['joint_upper']);old=rat(cr['old_reference_joint_upper']);req(du<old and du<=Fraction(1,10**23),'composition comparison')
 direct=[]
 for d in (13,31,41):
  paths=[f'certificate/optimized-{b}{d}.json'for b in 'xz']
  if not all((D/q).is_file()for q in paths):continue
  rows=[load(q)for q in paths]
  for file,row,b in zip(paths,rows,'xz'):
   req(row['passed'] and row['campaign_id']==pid and row['distance']==d and row['basis']==b,'axis receipt')
   req(row['new_graph_sha256']==sha(D/f'certificate/optimized-graph-{b}{d}.json'),'graph binding')
   req(row['native_source_sha256']==sha(D/'certificate/block_transfer.cpp'),'transfer binding')
   req(row['extraction_schedule_source_sha256']==sha(D/'extraction/schedule.py'),'extraction binding')
  total=min(Fraction(1),10_000_000*sum(rat(z['per_memory_upper'])for z in rows));proof={'distance':d,'qubits_per_patch':2*d*d-1,'modeled_qubits_per_basis_experiment':10_000_000*(2*d*d-1),'per_axis':{b:metric(rat(z['per_memory_upper']))for b,z in zip('xz',rows)},'joint':metric(total),'target_0_05_percent_met':total<=Fraction(5,10000),'target_1e_minus_23_met':total<=Fraction(1,10**23),'scope':'native RX/MRX assumption; independent categorical physical gate/reset/readout/idle noise p=.001; terminal basis-memory experiments; not arbitrary live state or hardware; exact producer proof, independently audited method and partial actual graph/injection checks'}
  direct.append(proof)
 req(direct and direct[-1]['distance']>=41,'d41 both axes required')
 normalized=load('audit/normalization-independent.json');req(normalized['passed'],'independent normalization');
 for row,ind in zip(direct,normalized['rows']):req(row['distance']==ind['distance'] and rat(row['joint']['probability'])==rat(ind['joint_upper']),'independent normalization mismatch')
 result={'passed':True,'problem_id':pid,'actual_specialists':6,'coordinators':1,'direct_noisy_memory':direct,'conditional_outer_preparation':{'joint':metric(du),'old_joint':metric(old),'physical_inner_slots':cr['physical_inner_slots'],'logical_capacity':cr['logical_capacity'],'unpriced_outer_execution':True,'scope':'ideal outer codeword prep and classical terminal decode; not end-to-end live fault tolerance'},'endpoint_r4_unchanged':True,'full_hardware_target_met':False,'integrated_geometry_samples':sum(q['ordinary']['block']['shots']for q in joint['rows']),'integrated_posterior_samples':sum(q['results']['correlated']['shots']for q in post['rows']),'analytical_fault_partitions':load('core/coverage.json')['exact_distinct_patterns_by_number_of_faulty_locations'],'scopes':{'geometry':'periodic two-lane candidate: simulated, conditional topology; no universal superiority','decoder':'order3 accuracy challenger, not universal or hardware','extraction':'actual native-X circuit rewrite, conditional physical primitive','certificate':'exact model bounds, not frequency measurements','composition':'conditional ideal outer prep/classical terminal decode','audit':'independent source/graph/short proof and replay evidence, not full proof rerun at all distances','core':'combined empirical panels and exact risk budget'}}
 if '--dry-run' in sys.argv:
  print(json.dumps(result,indent=2));return result
 with Ledger(D/'results/campaign.sqlite')as l:
  ids={}
  for role in ROLES:
   q=claims['claims'][role];r=l.get_unit(q['unit_id']);payload={'problem_id':pid,'scope':result['scopes'][role],'artifacts':{k:sha(D/k)for k in by_role[role]if (D/k).is_file()}}
   if r['state']=='done':
    eid=r['result_evidence'];stored=json.loads(l.db.execute('select body from evidence where evidence_id=?',(eid,)).fetchone()[0]);req(stored['payload']==payload,'sealed artifacts changed');ids[role]=eid;continue
   parents=[claims['base']]+(list(ids.values())if role in ('audit','core')else [])
   l.charge(q['unit_id'],role,q['fence'],'record-scoped-specialist-evidence',1);ids[role]=l.finish(q['unit_id'],role,q['fence'],payload,sources=parents)
  # Separate audited limited claims only. Do not mark the entire circuit proof independently replayed.
  for role,scope in [('geometry','actual geometry and selected circuit replay'),('composition','conditional exact arithmetic and matrices'),('core','independent selected combined empirical reruns and exact budget verification')]:
   l.verify_evidence(ids[role],'audit','pass',{'scope':scope,'full_ftqc_target':False})
  tip=l.tip();result.update(ledger_tip=tip,ledger_audit=l.audit(anchor=tip),units=ids);req(all(l.get_unit(i)['state']=='done'for i in range(len(ROLES))),'unfinished custody')
 (D/'results/admission.json').write_bytes(c.canonical_bytes(result));print(json.dumps(result,indent=2));return result
if __name__=='__main__':main()
