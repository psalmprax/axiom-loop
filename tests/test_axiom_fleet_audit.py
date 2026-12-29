import json, tempfile,unittest,hashlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts/research"))
from axiom_fleet_audit import audit,AuditError

class TestFleetAudit(unittest.TestCase):
 def test_admission_tampering_and_regression(self):
  with tempfile.TemporaryDirectory()as d:
   r=Path(d);e=r/'receipt.json';m=r/'manifest.json'
   e.write_text(json.dumps({'base':100,'after':90,'errors':0,'valid':True}))
   def ref(k):return {'artifact':'r','pointer':'/'+k}
   def manifest(outcome='improved'):
    return {'schema':'axiom-fleet/v1','projects':[{'repo':'owner/repo','baseline_identity':'frozen','verified_candidate_identity':'new','scope':'test fixture','stopping_rule':'two failed passes','limitations':'finite','outcome':outcome,'artifacts':{'r':{'path':'receipt.json','bytes':e.stat().st_size,'sha256':hashlib.sha256(e.read_bytes()).hexdigest(),'kind':'json'}},'metrics':[{'name':'instructions','unit':'count','direction':'min','before':ref('base'),'after':ref('after'),'primary':True}],'checks':[{'name':'errors','left':ref('errors'),'right':{'literal':0},'op':'eq'},{'name':'valid','left':ref('valid'),'right':{'literal':True},'op':'eq'}]}]}
   m.write_text(json.dumps(manifest()));self.assertEqual(audit(r,m)['improved'],1)
   e.write_text(json.dumps({'base':100,'after':101,'errors':0,'valid':True}))
   with self.assertRaises(AuditError):audit(r,m)
   m.write_text(json.dumps(manifest()))
   with self.assertRaises(AuditError):audit(r,m)
   e.write_text(json.dumps({'base':100,'after':100,'errors':0,'valid':True}));m.write_text(json.dumps(manifest('retained')))
   self.assertEqual(audit(r,m)['retained'],1)
   e.write_text(json.dumps({'base':100,'after':90,'errors':1,'valid':True}));m.write_text(json.dumps(manifest()))
   with self.assertRaises(AuditError):audit(r,m)
 def test_runner_and_pin(self):
  import subprocess
  from axiom_fleet_audit import runner
  with tempfile.TemporaryDirectory()as d:
   r=Path(d);repo=r/'repo';repo.mkdir()
   subprocess.run(['git','init','-q'],cwd=repo,check=True)
   (repo/'job.py').write_text('from pathlib import Path\nimport json\nPath("receipt.json").write_text(json.dumps(dict(verified=True)))\n')
   subprocess.run(['git','add','job.py'],cwd=repo,check=True)
   subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.com','commit','-qm','test'],cwd=repo,check=True)
   head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
   plan=r/'run.json';plan.write_text(json.dumps({'schema':'axiom-fleet-run/v1','jobs':[{'label':'ok','cwd':'repo','commit':head,'argv':['python','job.py'],'receipts':['receipt.json']}]}))
   result=runner(plan,r/'out');self.assertTrue(result['all_passed'])
   self.assertEqual(len(result['results'][0]['receipts']),1)
   (repo/'job.py').write_text('raise RuntimeError("modified")')
   self.assertFalse(runner(plan,r/'second')['all_passed'])
 def test_path_escape(self):
  from axiom_fleet_audit import under
  with tempfile.TemporaryDirectory()as d:
   with self.assertRaises(AuditError):under(Path(d),'../secret')
if __name__=='__main__':unittest.main()
