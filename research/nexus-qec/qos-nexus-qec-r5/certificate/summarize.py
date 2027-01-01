import json,hashlib
from pathlib import Path
from fractions import Fraction
P=Path(__file__).parent
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
camp=P.parent/'campaign.json';cid=json.loads(camp.read_text())['problem_id']
assert cid=='f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588'
rows=[]
for p in sorted(P.glob('*.json')):
 if p.name=='summary.json':continue
 j=json.loads(p.read_text())
 if not isinstance(j,dict) or 'per_memory_upper' not in j:continue
 assert j['passed'] and Fraction(j['per_memory_upper'])>0
 rows.append({'file':p.name,'sha256':h(p),'basis':j['basis'],'distance':j['distance'],'physical_qubits':j['physical_qubits'],'upper':j['per_memory_upper'],'float_display':j['per_memory_upper_float_display'],'optimized_native_X_reset_readout':j.get('optimized_native_X_reset_readout',False),'source_sha256':j.get('native_source_sha256'),'circuit_sha256':j['r1_circuit_sha256']})
unions=[]
for d in [13,31,41]:
 ps=[P/f'optimized-{b}{d}.json' for b in 'xz']
 if not all(p.exists() for p in ps):continue
 js=[json.loads(p.read_text()) for p in ps];assert all(x['optimized_native_X_reset_readout'] for x in js)
 v=min(Fraction(1),sum(Fraction(x['per_memory_upper']) for x in js)*10_000_000)
 unions.append({'distance':d,'logical_memories':10_000_000,'physical_wires':js[0]['physical_qubits']*10_000_000,'two_basis_joint_union_upper':str(v),'float_display':float(v),'target_met':v<=Fraction(1,10**23),'actual_axes_receipts':[p.name for p in ps]})
graph_comparisons=[]
for b,d in [('x',13),('z',13),('x',31),('z',31),('x',41),('z',41)]:
 old=(P if d==41 else P.parents[1]/'qos-nexus-qec-r2/circuit')/f'graph-{b}{d}.json'
 new=P/f'optimized-graph-{b}{d}.json'
 if not(old.exists() and new.exists()):continue
 a=json.loads(old.read_text());z=json.loads(new.read_text())
 assert len(a['graph'])==len(z['graph'])
 graph_comparisons.append({'basis':b,'distance':d,'old_sha256':h(old),'new_sha256':h(new),'edges':len(a['graph']),'changed_endpoints_or_labels':sum(x[:3]!=y[:3] for x,y in zip(a['graph'],z['graph'])),'changed_probability_or_weight':sum(x[3:]!=y[3:] for x,y in zip(a['graph'],z['graph']))})
files=[p for p in P.iterdir() if p.is_file() and p.name!='summary.json' and (p.suffix in ('.py','.cpp','.md','.json') or p.name in ('tests.log','tests-global.log','check-optimized.log','check-injection.log'))]
j={'passed':True,'campaign_id':cid,'scope':'exact circuit-level projected weighted MWPM, independent categorical physical locations p=.001, new optimized native RX/MRX repeated extraction where specified; no physical-device claim','rows':rows,'graph_comparisons':graph_comparisons,'two_basis_unions':unions,'target_admitted':any(x['target_met'] for x in unions),'manifest':{p.name:h(p) for p in sorted(files)},'independent_census_tests_native':4,'independent_census_tests_global':4,'prior_graph_pins':{p.name:h(p) for p in (P.parents[1]/'qos-nexus-qec-r2/circuit').glob('graph-*.json')},'extraction_source_sha256':h(P.parent/'extraction/schedule.py')}
(P/'summary.json').write_text(json.dumps(j,indent=2,sort_keys=True));print(h(P/'summary.json'))
