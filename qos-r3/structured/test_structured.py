import json,multiprocessing,shutil,tempfile,unittest
from pathlib import Path
import structured as s
def worker(path,initial,q):
    try:q.put(s.Checkpoint(path,initial).attempt('phase.chart.v1')['skipped'])
    except Exception as e:q.put(str(e))
class TestStructured(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'job.json';self.initial=s.descriptor('phase',10000000,'sandwich')
 def tearDown(self):self.tmp.cleanup()
 def use(self):return s.Checkpoint(self.path,self.initial)
 def test_invalid_descriptors(self):
    for changes in [dict(width=True),dict(initial='dirty'),dict(noise='depolarizing'),dict(scope='unitary'),dict(tiles=50001),dict(chain=1),dict(variant='bad'),dict(proof=True)]:
        with self.assertRaises(s.Refusal):s.validate(dict(self.initial,**changes))
 def test_changed_semantics(self):
    a=s.descriptor('ghz',100000,'chain','x');b=s.descriptor('ghz',100000,'balanced','z')
    self.assertNotEqual(s.semantic(a),s.semantic(b))
    self.assertNotEqual(s.semantic(self.initial),s.semantic(s.descriptor('phase',100000,'sandwich')))
 def test_restart_plateau_fresh(self):
    c=self.use();self.assertEqual(c.attempt('phase.complement.v1')['result']['decision'],'inapplicable');del c
    c=self.use();self.assertTrue(c.attempt('phase.complement.v1')['skipped'])
    self.assertEqual(c.attempt('phase.chart.v1')['result']['decision'],'admit')
    self.assertEqual(c.attempt('phase.complement.v1')['result']['decision'],'reject_tradeoff')
    self.assertEqual(c.status()['incumbent']['variant'],'chart')
    self.assertTrue(c.attempt('phase.complement.v1')['skipped'])
    self.assertTrue(self.use().attempt('phase.complement.v1')['skipped'])
 def test_weighted_policy_separate(self):
    c=s.Checkpoint(self.path,self.initial,policy='weighted-multiwire')
    self.assertEqual(c.attempt('phase.complement.v1')['result']['decision'],'inapplicable')
    self.assertEqual(c.attempt('phase.chart.v1')['result']['decision'],'admit')
    self.assertEqual(c.attempt('phase.complement.v1')['result']['decision'],'admit')
    self.assertEqual(c.status()['incumbent']['variant'],'complement')
    with self.assertRaises(s.Refusal):s.Checkpoint(self.path,self.initial,policy='pareto')
 def test_tampered_result(self):
    c=self.use();c.attempt('phase.chart.v1');d=s.read_json(self.path);d['events'][0]['result']['candidate']['tiles']=1;s.write_atomic(self.path,d)
    with self.assertRaises(s.Refusal):self.use()
 def test_rehashed_forgery(self):
    c=self.use();c.attempt('phase.chart.v1');d=s.read_json(self.path);e=d['events'][0];e['result']['proof']['local_exhaustive']=0;e.pop('hash');d['events'][0]=s.sealed(e);d['head']=d['events'][0]['hash'];s.write_atomic(self.path,d)
    with self.assertRaises(s.Refusal):self.use()
 def test_changed_pass_fingerprint(self):
    c=self.use();c.attempt('phase.chart.v1');d=s.read_json(self.path);d['events'][0]['pass_fingerprint']='0'*64;s.write_atomic(self.path,d)
    with self.assertRaises(s.Refusal):self.use()
 def test_wrong_base(self):
    self.use()
    with self.assertRaises(s.Refusal):s.Checkpoint(self.path,s.descriptor('phase',100000,'sandwich'))
 def test_unknown_pass(self):
    with self.assertRaises(s.Refusal):self.use().attempt('arbitrary.remote.code')
 def test_duplicate_json(self):
    self.path.write_text('{"base":{},"base":{},"events":[],"head":""}')
    with self.assertRaises(s.Refusal):self.use()
 def test_pin_changed(self):
    c=self.use();c.attempt('phase.chart.v1')
    key='phase_source';old=s.PINS[key];s.PINS[key]=(old[0],'0'*64)
    try:
       with self.assertRaises(s.Refusal):self.use()
    finally:s.PINS[key]=old
 def test_pin_actual_bytes(self):
    oldroot=s.ROOT
    try:
      s.ROOT=Path(self.tmp.name)
      rel,_=s.PINS['phase_source'];p=s.ROOT/rel;p.parent.mkdir(parents=True);p.write_text('forged')
      with self.assertRaises(s.Refusal):s.pin('phase_source')
    finally:s.ROOT=oldroot
 def test_lock_two_processes(self):
    self.use();ctx=multiprocessing.get_context('fork');q=ctx.Queue()
    ps=[ctx.Process(target=worker,args=(self.path,self.initial,q))for _ in range(2)]
    for p in ps:p.start()
    results=[q.get(timeout=5)for _ in ps]
    for p in ps:p.join(5);self.assertEqual(p.exitcode,0)
    # First admits; second records inapplicable because new incumbent differs.
    self.assertEqual(results,[False,False])
    c=self.use();self.assertEqual(c.status()['events'],2);self.assertTrue(c.attempt('phase.chart.v1')['skipped'])
 def test_ghz_evidence_separation(self):
    a=s.descriptor('ghz',10000000,'chain','x');r=s.derive(a,'ghz.balance.v1')
    self.assertEqual(r['result'] if 'result'in r else r['decision'],'admit')
    self.assertEqual(r['proof']['evidence']['balanced10m-x']['shots'],64)
    self.assertEqual(r['proof']['separate_exact_support_evidence']['shots'],8192)
    self.assertTrue(r['proof']['separate_exact_support_evidence']['not_literal'])
if __name__=='__main__':unittest.main()
