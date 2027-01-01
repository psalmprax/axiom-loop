import json,hashlib
from pathlib import Path
from fractions import Fraction
P=Path(__file__).parent
OLD=P.parents[1]/'qos-nexus-qec-r5/certificate'
def h(p):
 with open(p,'rb') as f:
  s=hashlib.sha256()
  while block:=f.read(1<<20):s.update(block)
 return s.hexdigest()
def row(name,d,prefix,root):
 ps=[root/f'{prefix}-{b}{d}.json' for b in 'xz']
 js=[json.loads(p.read_text()) for p in ps]
 assert all(j['passed'] and j['distance']==d for j in js)
 f=sum(Fraction(j['per_memory_upper']) for j in js)
 return {'name':name,'distance':d,'extraction_rounds':d,'physical_wires':10_000_000*(2*d*d-1),'risk_upper':str(min(Fraction(1),10_000_000*f)),'float_display':float(min(Fraction(1),10_000_000*f)),'target_1e_minus_23_met':10_000_000*f<=Fraction(1,10**23),'axes':[{ 'basis':j['basis'],'receipt':str(p.relative_to(P.parents[1])),'receipt_sha256':h(p),'upper':j['per_memory_upper'],'circuit_sha256':j['r1_circuit_sha256'],'graph_sha256':j.get('new_graph_sha256') or j.get('r2_graph_sha256'),'finite_upper':j['finite_upper'],'tail_upper':j['tail_upper']} for j,p in zip(js,ps)]}
rows=[row('R5 d41 baseline',41,'optimized',OLD),row('R6 d41 strict same-resource terminal norm',41,'matched',P),row('R6 d51 actual risk/resource frontier',51,'optimized',P)]
a,b,c=[Fraction(r['risk_upper']) for r in rows];assert 0<c<b<a and rows[0]['physical_wires']==rows[1]['physical_wires']<rows[2]['physical_wires']
files=[p for p in P.iterdir() if p.is_file() and p.name!='summary.json' and (p.suffix in ('.py','.cpp','.md','.json') or p.name=='tests.log')]
j={'passed':True,'scope':'Direct noisy repeated extraction circuit memory, independent categorical p=.001 native RX/MRX, projected integer weighted matching, both readout bases, d rounds. No device or active logical gate claim.','sealed_r5_summary_sha256':h(OLD/'summary.json'),'profiles':rows,'strict_same_resource_improvement':True,'d51_is_resource_tradeoff':True,'d41_risk_reduction':str(1-b/a),'d51_vs_d41_risk_ratio':str(b/c),'target_admitted':False,'native_tests':5,'manifest':{p.name:h(p) for p in sorted(files)},'prior_graph_pins':{p.name:h(p) for p in OLD.glob('optimized-graph-?41.json')},'extraction_source_sha256':h(OLD.parent/'extraction/schedule.py')}
(P/'summary.json').write_text(json.dumps(j,sort_keys=True,indent=2));print(h(P/'summary.json'))
