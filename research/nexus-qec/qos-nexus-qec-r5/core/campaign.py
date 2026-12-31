"""Scope-separated R5 research custody under pinned NEXUS ledger."""
from pathlib import Path
import hashlib,sys,json
D=Path(__file__).resolve().parents[1];ROOT=D.parent
LOOP=ROOT/'qos-nexus-qec-r3'/'support'
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
ROLES=('geometry','decoder','composition','certificate','extraction','audit','core')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def init():
 r4=ROOT/'qos-nexus-qec-r4';p=json.loads((r4/'campaign.json').read_text()); parent=json.loads((r4/'results/admission.json').read_text());prior=r4/'circuit/summary.json'
 prov={'repository':'psalmprax/axiom-loop','revision':'f5d3ef57b34aee0eddc62b1383a4d70b3d7f1360','path':'axiom_loop/nexus/contract.py','sha256':sha(LOOP/'axiom_loop/nexus/contract.py')}
 problem=c.make_problem(domain='mixed',inputs={'previous_problem_id':p['problem_id'],'prior_circuit_summary_sha256':sha(prior),'prior_endpoint_admission_sha256':sha(r4/'results/admission.json'),'previous_custody_tip':parent['ledger_tip'],'width':10_000_000,'target_joint_upper':c.rational(1,10**23),'assignments':list(ROLES)},objective='Optimize repeated circuit-level QEC, preserve endpoint R4 benchmark independently, certify any replacement under identical or explicit noise contract.',assumptions=['independent categorical Pauli faults at specified gate, idle, reset, readout locations; correlated outcomes at locations allowed','separate joint hardware-fault target and endpoint-memory target','six actual specialists, one coordinator; analytic coverage distinct from executions'],units={'probability':[0]*7,'qubits':[0]*7},constraints=['no cross-contract promotion','no extrapolation of statistical samples to unobserved extreme tails','actual measured hardware claims require hardware evidence','each specialist owns exclusive artifact namespace'],provenance=[prov])
 pid=c.content_id(problem);body={'problem_id':pid,'problem':problem};(D/'campaign.json').write_bytes(c.canonical_bytes(body));out=D/'results';out.mkdir(exist_ok=True)
 with Ledger(out/'campaign.sqlite',budget=7)as ledger:
  base=ledger.evidence('r4-baseline',{'problem_id':pid,'r4_problem_id':p['problem_id'],'r4_circuit_summary_sha256':sha(prior),'original_r4_tip':parent['ledger_tip'],'scope':'R4 private sealed archive, prior endpoint and circuit contracts remain separate'})
  claims={}
  for i,key in enumerate(ROLES):
   ledger.register_unit(i,{'problem_id':pid,'role':key,'unit':'exclusive specialist result custody'},1,exclusion_key=pid+':'+key)
   row=ledger.get_unit(i);claims[key]=ledger.claim(i,key,3600000)if row['state']=='pending' else {'unit_id':i,'worker':key,'fence':row['fence']}
  (out/'claims.json').write_bytes(c.canonical_bytes({'problem_id':pid,'base':base,'claims':claims,'tip':ledger.tip()}))
 return pid
if __name__=='__main__':print(init())
