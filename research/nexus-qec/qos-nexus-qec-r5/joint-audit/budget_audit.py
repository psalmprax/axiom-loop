from pathlib import Path
from fractions import Fraction as F
import json,sys,hashlib,copy
D=Path(__file__).parent;R=D.parent.parent
sys.path.insert(0,str(D.parent/'core'))
import budget
p=D.parent/'core/budget.json';doc=json.loads(p.read_text());registry=budget.mint_prior(R/'qos-nexus-qec-r4');assert registry==doc['registry']
for cert in registry.values():
 file=R/cert['source'];assert hashlib.sha256(file.read_bytes()).hexdigest()==cert['evidence_sha256']
expected=10_000_000*(F(registry['x13']['risk_upper'])+F(registry['z13']['risk_upper']))
assert F(doc['prior_both_basis_d13']['uncapped_union_upper'])==expected
assert F(doc['prior_both_basis_d13']['verified_model_union_upper'])==1 and doc['prior_both_basis_d13']['target_met'] is False
x=budget.job('a','x','x13',parallel=10)
neg=[]
for key,val in [('mode','live_quantum_memory'),('mode','logical_gate'),('basis','z'),('rounds',31),('noise','unknown'),('repetitions',True),('parallel',0),('certificate','none')]:
 j=dict(x);j[key]=val
 try:budget.evaluate([j],registry)
 except ValueError:neg.append(key+':'+str(val))
 else:raise AssertionError(key)
bad=copy.deepcopy(registry);bad['x13']['evidence_kind']='sampled'
try:budget.evaluate([x],bad)
except ValueError:neg.append('empirical')
else:raise AssertionError('empirical accepted')
# Trust boundary: evaluator consumes trusted in-process registry, not itself an external certificate verifier.
# Minting checks pinned source bytes; public API must never accept client-editable registry.
r={'passed':True,'campaign_id':doc['campaign_id'],'budget_receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'exact_union_rederived':str(expected),'target_met':False,'negative_controls':neg,'trusted_registry_boundary':'mint_prior binds known bytes and scope, evaluate assumes caller supplies trusted registry; arbitrary mutable registry must not be externally client-controlled.'}
(D/'budget-audit.json').write_text(json.dumps(r,sort_keys=True,separators=(',',':')))
