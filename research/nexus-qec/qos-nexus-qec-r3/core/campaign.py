from pathlib import Path
import hashlib,sys,json
D=Path(__file__).resolve().parents[1];ROOT=D.parent;LOOP=ROOT/'qos-repo' if (ROOT/'qos-repo/axiom_loop/nexus/contract.py').exists()else D/'support'
sys.path.insert(0,str(LOOP))
from axiom_loop.nexus import contract as c
from axiom_loop.nexus.ledger import Ledger
R2=ROOT/'qos-nexus-qec-r2';ROLES=('ordered','geometry','lane','surface','circuit','audit','mixed')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def init():
 p=json.loads((R2/'campaign.json').read_text()); parent=json.loads((R2/'results/admission.json').read_text());src=R2/'extended/certificate.json';r=json.loads(src.read_text());prov={'repository':'psalmprax/axiom-loop','revision':'033dd79ac72e64b5ce3a1bac9a1283279e746346','path':'qos-nexus-qec-r2/extended/certificate.json','sha256':sha(src)}
 problem=c.make_problem(domain='mixed',inputs={'previous_problem_id':p['problem_id'],'previous_custody_tip':parent['ledger_tip'],'width':10_000_000,'target_joint_upper':c.rational(1,10**13),'baseline_joint_upper':r['joint_upper'],'baseline_physical':r['physical'],'assignments':list(ROLES)},objective='Tighten 10M endpoint logical joint error to 1e-13 while preserving the original contract and improving or retaining the modeled footprint.',assumptions=['13 independent data-noise windows and terminal readout, p=1/1000; ideal preparation/control/reset; separate destructive X/Z readouts','distinguish live surface memory, circuit noise, and ideal endpoint scopes','workers are six actual specialists plus coordinator; analytical patterns are not literal workers'],units={'probability':[0]*7,'qubits':[0]*7},constraints=['certify actual matrices and exact rational joint bound, include padding and all declared ancillas','never claim active fault-tolerant circuit from endpoint proof','no concurrent producer responsibility overlap'],provenance=[prov])
 pid=c.content_id(problem);body={'problem_id':pid,'problem':problem};(D/'campaign.json').write_bytes(c.canonical_bytes(body));out=D/'results';out.mkdir(exist_ok=True)
 with Ledger(out/'campaign.sqlite',budget=7)as ledger:
  base=ledger.evidence('r2-baseline',{'problem_id':pid,'r2_problem_id':p['problem_id'],'r2_certificate_sha256':sha(src),'original_r2_tip':parent['ledger_tip'],'scope':'local R2 exact prior proof, restored from sealed Library archive; not published'})
  claims={}
  for i,key in enumerate(ROLES):
   ledger.register_unit(i,{'problem_id':pid,'role':key,'unit':'exclusive result custody; roles assigned separately before ledger creation'},1,exclusion_key=pid+':'+key)
   row=ledger.get_unit(i);claims[key]=ledger.claim(i,key,3600000)if row['state']=='pending' else {'unit_id':i,'worker':key,'fence':row['fence']}
  (out/'claims.json').write_bytes(c.canonical_bytes({'problem_id':pid,'base':base,'claims':claims,'tip':ledger.tip()}))
 return pid
if __name__=='__main__':print(init())
