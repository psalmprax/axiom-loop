from pathlib import Path
import hashlib,sys,json
D=Path(__file__).resolve().parents[1];ROOT=D.parent;LOOP=ROOT/'qos-repo' if (ROOT/'qos-repo/axiom_loop/nexus/contract.py').exists()else ROOT/'qos-nexus-qec-r3'/'support'
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
R3=ROOT/'qos-nexus-qec-r3';ROLES=('ordered','geometry','erasure','surface','circuit','audit','flagpack')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def init():
 p=json.loads((R3/'campaign.json').read_text()); parent=json.loads((R3/'results/admission.json').read_text());src=R3/'block/certificate.json';r=json.loads(src.read_text());prov={'repository':'psalmprax/axiom-loop','revision':'f5d3ef57b34aee0eddc62b1383a4d70b3d7f1360','path':'axiom_loop/nexus/contract.py','sha256':sha(LOOP/'axiom_loop/nexus/contract.py')}
 problem=c.make_problem(domain='mixed',inputs={'previous_problem_id':p['problem_id'],'previous_local_certificate_sha256':sha(src),'previous_custody_tip':parent['ledger_tip'],'width':10_000_000,'target_joint_upper':c.rational(1,10**23),'baseline_joint_upper':r['joint_upper'],'baseline_physical':r['physical'],'assignments':list(ROLES)},objective='Tighten 10M endpoint logical joint error to 1e-23 while preserving the original contract and improving or retaining the modeled footprint.',assumptions=['13 independent data-noise windows and terminal readout, p=1/1000; ideal preparation/control/reset; separate destructive X/Z readouts','distinguish live surface memory, circuit noise, and ideal endpoint scopes','workers are six actual specialists plus coordinator; analytical patterns are not literal workers'],units={'probability':[0]*7,'qubits':[0]*7},constraints=['certify actual matrices and exact rational joint bound, include padding and all declared ancillas','never claim active fault-tolerant circuit from endpoint proof','no concurrent producer responsibility overlap'],provenance=[prov])
 pid=c.content_id(problem);body={'problem_id':pid,'problem':problem};(D/'campaign.json').write_bytes(c.canonical_bytes(body));out=D/'results';out.mkdir(exist_ok=True)
 with Ledger(out/'campaign.sqlite',budget=7)as ledger:
  base=ledger.evidence('r3-baseline',{'problem_id':pid,'r3_problem_id':p['problem_id'],'r3_certificate_sha256':sha(src),'original_r3_tip':parent['ledger_tip'],'scope':'local R3 exact prior proof, restored from sealed Library archive; not published, revision refers to inherited NEXUS source only'})
  claims={}
  for i,key in enumerate(ROLES):
   ledger.register_unit(i,{'problem_id':pid,'role':key,'unit':'exclusive result custody; roles assigned separately before ledger creation'},1,exclusion_key=pid+':'+key)
   row=ledger.get_unit(i);claims[key]=ledger.claim(i,key,3600000)if row['state']=='pending' else {'unit_id':i,'worker':key,'fence':row['fence']}
  (out/'claims.json').write_bytes(c.canonical_bytes({'problem_id':pid,'base':base,'claims':claims,'tip':ledger.tip()}))
 return pid
if __name__=='__main__':print(init())
