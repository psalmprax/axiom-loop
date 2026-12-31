from verdict import *
import unittest,tempfile,subprocess,copy,shutil
HERE=Path(__file__).parent;ROOT=HERE.parents[1];ENGINE=ROOT/'qos-nexus-qec-r6/optimizer/engine.py';ADAPTER=HERE/'fixture_adapter.py'
class Cli(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.work=Path(self.tmp.name)/'w'
 def tearDown(self):self.tmp.cleanup()
 def engine(self,*a):
    return subprocess.run([sys.executable,str(ENGINE),str(ADAPTER),str(self.work),*a],capture_output=True,text=True)
 def runbase(self):
    a=self.engine('--kill-after','1');self.assertEqual(a.returncode,73,a.stderr)
    b=self.engine('--max-jobs','20','--max-rounds','4');self.assertEqual(b.returncode,0,b.stderr)
    r=json.loads((self.work/'receipt.json').read_text())
    self.assertEqual(r['actual_completed_evaluations'],8);self.assertEqual(r['unique_candidates'],3)
    self.assertEqual(r['incumbent_config'],{'level':1});return r
 def test_resume_duplicates(self):
    r=self.runbase();v=verify(self.work,r['identity']);self.assertEqual(v['actual_completed_evaluations'],8)
    p=subprocess.run([sys.executable,str(HERE/'verdict.py'),str(self.work),'--identity',r['identity'],'--checkpoint',r['checkpoint_sha256']],capture_output=True,text=True)
    self.assertEqual(p.returncode,0,p.stderr)
    b=self.engine('--max-jobs','20','--max-rounds','4','--anchor',r['checkpoint_sha256']);self.assertEqual(b.returncode,0,b.stderr)
    q=json.loads((self.work/'receipt.json').read_text());self.assertEqual(q['attempts'],r['attempts'])
 def test_false_counts_and_stale_artifact(self):
    r=self.runbase();p=self.work/'receipt.json';x=copy.deepcopy(r);x['actual_completed_evaluations']=9;p.write_text(json.dumps(x))
    with self.assertRaises(ValueError):verify(self.work,r['identity'])
    p.write_text(json.dumps(r));j=next(x for x in r['jobs']if x['state']=='complete');f=self.work/j['output']/'fixture.json';f.write_text('mutated')
    with self.assertRaises(ValueError):verify(self.work,r['identity'])
 def test_corrupted_checkpoint(self):
    r=self.runbase();db=sqlite3.connect(self.work/'checkpoint.sqlite')
    try:db.execute("UPDATE candidates SET config='{}' WHERE id=?",(r['baseline'],));db.commit()
    finally:db.close()
    with self.assertRaises(ValueError):verify(self.work,r['identity'],r['checkpoint_sha256'])
    x=self.engine('--anchor',r['checkpoint_sha256']);self.assertNotEqual(x.returncode,0)
 def test_rehashed_forgery_without_external_anchor(self):
    r=self.runbase();db=sqlite3.connect(self.work/'checkpoint.sqlite');db.row_factory=sqlite3.Row
    j=db.execute("SELECT * FROM jobs WHERE state='complete' LIMIT 1").fetchone()
    forged=json.loads(j['result']);forged['empirical_error']['fails']=0
    db.execute("UPDATE jobs SET result=?,result_sha=? WHERE id=? AND seed=?",(canonical(forged).decode(),digest(forged),j['id'],j['seed']));db.commit()
    snap={t:[dict(x)for x in db.execute('SELECT * FROM '+t+' ORDER BY '+order)]for t,order in TABLES.items()};db.close()
    r['jobs']=snap['jobs'];r['checkpoint_sha256']=digest(snap)
    (self.work/'receipt.json').write_text(json.dumps(r))
    with self.assertRaises(ValueError):verify(self.work,r['identity'])
 def test_duplicate_proposal(self):
    r=self.runbase();db=sqlite3.connect(self.work/'checkpoint.sqlite');db.row_factory=sqlite3.Row
    row=db.execute('SELECT * FROM rounds WHERE number=0').fetchone();a=json.loads(row['proposals']);a.append(a[0])
    db.execute('UPDATE rounds SET proposals=? WHERE number=0',(canonical(a).decode(),));db.commit()
    snap={t:[dict(x)for x in db.execute('SELECT * FROM '+t+' ORDER BY '+order)]for t,order in TABLES.items()};db.close()
    r['rounds']=snap['rounds'];r['checkpoint_sha256']=digest(snap);(self.work/'receipt.json').write_text(json.dumps(r))
    with self.assertRaises(ValueError):verify(self.work,r['identity'])
 def test_source_revision_refused_without_migration(self):
    local=Path(self.tmp.name)/'adapter.py';shutil.copyfile(ADAPTER,local)
    cmd=[sys.executable,str(ENGINE),str(local),str(self.work),'--max-jobs','20','--max-rounds','4']
    a=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stderr)
    r=json.loads((self.work/'receipt.json').read_text())
    local.write_text(local.read_text()+'\n# source revision\n')
    b=subprocess.run(cmd+['--anchor',r['checkpoint_sha256']],capture_output=True,text=True);self.assertNotEqual(b.returncode,0)
    with self.assertRaises(ValueError):verify(self.work,r['identity'],r['checkpoint_sha256'])
 def test_contract(self):
    a=result_stub();b=copy.deepcopy(a);b['contract']['rounds']=2
    self.assertEqual(compare([a],[b]),(False,False))
    b=copy.deepcopy(a);b['scope']='ideal_endpoint';self.assertEqual(compare([a],[b]),(False,False))
    b=copy.deepcopy(a);b['empirical_error']['shots']=0
    with self.assertRaises(ValueError):vector(b)
    b=copy.deepcopy(a);b['target_met']=True
    with self.assertRaises(ValueError):vector(b)
    b=copy.deepcopy(a);b['risk_upper']='0'
    with self.assertRaises(ValueError):vector(b)
def result_stub():
 return {'scope':'synthetic_test_only','contract':{'model':'synthetic','rounds':1},'empirical_error':{'fails':0,'shots':10},'resources':{'x':1},'artifacts':{'test':'0'*64}}
if __name__=='__main__':unittest.main()
