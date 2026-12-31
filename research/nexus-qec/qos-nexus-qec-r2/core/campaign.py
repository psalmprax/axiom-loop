"""NEXUS-QOS-QEC R2 campaign and result-custody ledger."""
from pathlib import Path
import hashlib,sys,json
D=Path(__file__).resolve().parents[1];ROOT=D.parent;LOOP=ROOT/'qos-repo' if (ROOT/'qos-repo/axiom_loop/nexus/contract.py').exists()else ROOT
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
R1=ROOT/'qos-nexus-qec'
ROLES=('bch','geometry','lane','surface','circuit','audit','extended')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def init():
 p=json.loads((R1/'campaign.json').read_text()); parent=json.loads((R1/'results/admission.json').read_text());src=R1/'rate-bound/output/rate-bound-receipt.json';r=json.loads(src.read_text());a=r['profiles'][0]
 prov={'repository':'psalmprax/axiom-loop','revision':'86b293e07b5397e107100b17bde309a29b44cc12','path':'qos-nexus-qec/rate-bound/output/rate-bound-receipt.json','sha256':sha(src)}
 problem=c.make_problem(domain='mixed',inputs={'previous_problem_id':p['problem_id'],'previous_custody_tip':parent['ledger_tip'],'width':10_000_000,'target_joint_upper':c.rational(1,100_000_000),'baseline_joint_upper':a['both_basis_target_union_upper'],'baseline_physical':a['modeled_data_and_syndrome_qubits'],'assignments':list(ROLES)},objective='Tighten 10M endpoint logical joint error while preserving the original contract and improving or retaining the modeled footprint.',assumptions=['13 independent data-noise windows and terminal readout, p=1/1000; ideal preparation/control/reset; separate destructive X/Z readouts','distinguish live surface memory, circuit noise, and ideal endpoint scopes','workers are six actual specialists plus coordinator; analytical patterns are not literal workers'],units={'probability':[0]*7,'qubits':[0]*7},constraints=['certify actual matrices and exact rational joint bound, include padding and all declared ancillas','never claim active fault-tolerant circuit from endpoint proof','no concurrent producer responsibility overlap'],provenance=[prov])
 pid=c.content_id(problem);body={'problem_id':pid,'problem':problem};(D/'campaign.json').write_bytes(c.canonical_bytes(body));out=D/'results';out.mkdir(exist_ok=True)
 with Ledger(out/'campaign.sqlite',budget=7)as ledger:
  base=ledger.evidence('r1-baseline',{'problem_id':pid,'r1_problem_id':p['problem_id'],'r1_rate_receipt_sha256':sha(src),'original_r1_tip':parent['ledger_tip'],'scope':'local R1 exact prior proof; local commit not published'})
  claims={}
  for i,key in enumerate(ROLES):
   ledger.register_unit(i,{'problem_id':pid,'role':key,'unit':'exclusive result custody; roles assigned separately before ledger creation'},1,exclusion_key=pid+':'+key)
   row=ledger.get_unit(i);claims[key]=ledger.claim(i,key,3600000)if row['state']=='pending' else {'unit_id':i,'worker':key,'fence':row['fence']}
  (out/'claims.json').write_bytes(c.canonical_bytes({'problem_id':pid,'base':base,'claims':claims,'tip':ledger.tip()}))
 return pid
if __name__=='__main__':print(init())
