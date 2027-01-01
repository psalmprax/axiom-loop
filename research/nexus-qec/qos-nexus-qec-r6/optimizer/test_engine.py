import os,subprocess,tempfile,unittest,sqlite3,json,sys
from pathlib import Path
from engine import Engine,compare,SEEDS,HOLDOUT
D=Path(__file__).parent
A=D/'test_adapter.py'
class TestEngine(unittest.TestCase):
 def test_kill_restart_anchor_rejection(self):
  with tempfile.TemporaryDirectory()as w:
   z=subprocess.run([sys.executable,str(D/'engine.py'),str(A),w,'--kill-after','3'],capture_output=True)
   self.assertEqual(z.returncode,73,z.stderr)
   e=Engine(A,w);r=e.run();self.assertEqual(r['state'],'admitted');self.assertEqual(r['incumbent_config'],{'v':3});self.assertEqual(r['refused_jobs'],1);self.assertEqual(r['unique_candidates'],5)
   self.assertEqual(r['actual_completed_evaluations'],10);self.assertEqual(r['attempts'],11)
   self.assertEqual(r['finalization'][0]['selected'],r['incumbent']);anchor=r['checkpoint_sha256'];e.close()
   e=Engine(A,w,anchor);z=e.run();e.close();self.assertEqual(z['checkpoint_sha256'],anchor);self.assertEqual(z['actual_completed_evaluations'],10)
   f=sqlite3.connect(Path(w)/'checkpoint.sqlite');f.execute("UPDATE jobs SET result_sha=? WHERE state='complete'",('0'*64,));f.commit();f.close()
   with self.assertRaises(ValueError):Engine(A,w,anchor)
 def test_mid_evaluation_crash_fresh_rollback(self):
  with tempfile.TemporaryDirectory()as w:
   a=D/'crash_adapter.py';z=subprocess.run([sys.executable,str(D/'engine.py'),str(a),w],capture_output=True)
   self.assertEqual(z.returncode,74,z.stderr)
   e=Engine(a,w);r=e.run();self.assertEqual(r['state'],'rollback_or_unchanged');self.assertEqual(r['incumbent_config'],{'v':0});self.assertEqual(r['actual_completed_evaluations'],6);self.assertEqual(r['attempts'],7)
   self.assertNotEqual(r['finalization'][0]['provisional'],r['finalization'][0]['selected']);e.close()
   e=Engine(a,w,r['checkpoint_sha256']);rr=e.run(max_rounds=99);e.close();self.assertEqual(rr['checkpoint_sha256'],r['checkpoint_sha256']);self.assertEqual(rr['attempts'],7)
 def test_malformed_contract(self):
  b={'scope':'a','empirical_error':{'fails':1,'shots':10},'resources':{'x':1}}
  c=dict(b);c['scope']='b';self.assertEqual(compare([b,c],[b,b]),(False,False))
  x=dict(b);x['empirical_error']={'fails':0,'shots':10};self.assertEqual(compare([x],[b]),(True,True))
 def test_refused_writer_releases_handle(self):
  with tempfile.TemporaryDirectory() as w:
   first=Engine(A,w)
   try:
    with self.assertRaises(BlockingIOError):Engine(A,w)
   finally:first.close()
   with self.assertRaises(ValueError):Engine(A,w,'0'*64)
   reopened=Engine(A,w)
   reopened.close()
 def test_budget_resume(self):
  with tempfile.TemporaryDirectory()as w:
   e=Engine(A,w);r=e.run(max_jobs=2);self.assertEqual(r['state'],'budget');e.close()
   e=Engine(A,w);r=e.run(max_jobs=100);self.assertEqual(r['state'],'admitted');e.close()
if __name__=='__main__':unittest.main()
