from pathlib import Path
import json, hashlib
from fractions import Fraction
P=Path(__file__).resolve().parent
R=P.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
camp=P.parent/'campaign.json'
rows=[]
for b,d in [('x',13),('z',13),('x',31)]:
 old=R/'qos-nexus-qec-r3/circuit'/f'tight-{b}{d}.json'
 variants=[p for p in (P/f'triangle-{b}{d}.json',P/f'two-triangle-{b}{d}.json',P/f'block-{b}{d}.json') if p.exists()]
 oldf=Fraction(json.loads(old.read_text())['per_memory_upper'])
 measures=[]
 for p in variants:
  q=json.loads(p.read_text());f=Fraction(q['per_memory_upper'])
  assert q['passed'] and f<oldf and not q['target_5e_minus_31_pass']
  measures.append({'receipt':p.name,'sha256':sha(p),'upper':str(f),'float_display':float(f),'reduction_fraction':str(1-f/oldf),'reduction_percent_display':100*float(1-f/oldf),'oriented_triangles':q['oriented_triangles'],'oriented_quadrangles':q.get('oriented_quadrangles',0)})
 rows.append({'basis':b,'distance':d,'r3_receipt_sha256':sha(old),'r3_upper':str(oldf),'r3_float_display':float(oldf),'r4':measures,'one_basis_joint_10M_upper':1})
files=[p for p in P.iterdir() if p.is_file() and p.name!='summary.json' and p.suffix in ('.py','.md','.json') or p.name=='test-block.log']
result={'passed':True,'campaign_id':json.loads(camp.read_text())['problem_id'],'scope':'finite exact rational certificate tightening for unchanged circuit-level projected weighted MWPM at p=.001; no actual logical-error reduction or target claim',
'per_basis_per_memory_target':'1/2000000000000000000000000000000','target_admitted':False,'rows':rows,
'prior_inputs':{str(p.relative_to(R)):sha(p) for p in (R/'qos-nexus-qec-r2/circuit').glob('graph-*.json')},
'manifest':{p.name:sha(p) for p in sorted(files)},'independent_tests':4,'joint_target':'1e-23 over 10M and both bases; union upper remains 1'}
(P/'summary.json').write_text(json.dumps(result,indent=2,sort_keys=True))
print(sha(P/'summary.json'))
