from pathlib import Path
import tempfile,unittest,copy,json,concurrent.futures
import selector as s
class TestSelector(unittest.TestCase):
 def make(self,p,n=100000,m='none'):
  return s.Checkpoint(Path(p)/'checkpoint.json',s.descriptor(n,m))
 def test_all_incumbents(self):
  with tempfile.TemporaryDirectory()as t:
   for n,m in [(100000,'none'),(100000,'single'),(10000000,'all')]:
    p=Path(t)/m;c=self.make(p,n,m)
    a=c.attempt('tensor.rank2.v1');self.assertEqual(a['result']['decision'],'admit');self.assertEqual(a['incumbent']['representation'],'rank2')
    b=c.attempt('tensor.bond1.obstruction.v1');self.assertEqual(b['result']['decision'],'reject_proven_bond_lower_bound')
    self.assertEqual(b['result']['proof']['determinant'],[-1,-1,0,0]);before=c.path.read_bytes()
    c=self.make(p,n,m);self.assertEqual(c.status()['events'],2);self.assertTrue(c.attempt('tensor.bond1.obstruction.v1')['reused'])
    self.assertEqual(before,c.path.read_bytes());self.assertEqual(c.status()['new_samples'],0);self.assertEqual(c.status()['metrics']['max_bond'],2)
 def test_refusals(self):
  base=s.descriptor(100000,'none');cases=[]
  for k,v in [('topology','arbitrary'),('initial','dirty'),('noise','depolarizing'),('width',100001),('mode','all'),('terminal','adaptive'),('representation','bond1')]:
   d=copy.deepcopy(base);d[k]=v;cases.append(d)
  d=copy.deepcopy(base);d['stages'].reverse();cases.append(d)
  d=copy.deepcopy(base);d['unverified']=True;cases.append(d)
  with tempfile.TemporaryDirectory()as t:
   for d in cases:
    with self.assertRaises(s.Refusal):s.Checkpoint(Path(t)/'check.json',d)
   c=self.make(t);old=c.path.read_bytes()
   with self.assertRaises(s.Refusal):c.attempt('bad-pass')
   self.assertEqual(old,c.path.read_bytes())
 def test_tamper_even_rehashed(self):
  with tempfile.TemporaryDirectory()as t:
   c=self.make(t);c.attempt('tensor.rank2.v1');c.attempt('tensor.bond1.obstruction.v1')
   d=s.parse(c.path);d['events'][1]['result']['proof']['determinant']=[0,0,0,0]
   event=d['events'][1];event.pop('hash');event=s.sealed(event);d['events'][1]=event;d['head']=event['hash'];s.atomic(c.path,d)
   with self.assertRaises(s.Refusal):c.status()
 def test_bad_evidence(self):
  with tempfile.TemporaryDirectory()as t:
   c=self.make(t);a=s.PINS['r2'];s.PINS['r2']=(a[0],'0'*64)
   try:
    with self.assertRaises(s.Refusal):c.attempt('tensor.rank2.v1')
   finally:s.PINS['r2']=a
 def test_local_corruption(self):
  bank=s.parse(s.ROOT/'qos-r2/tensor/template-bank.json');self.assertEqual(s.local_proof(bank),100)
  a=bank['layout'][0];bank['tensors'][a]['entries'][0][0][0][0]+=1
  with self.assertRaises(s.Refusal):s.local_proof(bank)
 def test_concurrent_duplicate(self):
  with tempfile.TemporaryDirectory()as t:
   c=self.make(t);c.attempt('tensor.rank2.v1')
   with concurrent.futures.ThreadPoolExecutor(4)as e:results=list(e.map(lambda _:self.make(t).attempt('tensor.bond1.obstruction.v1'),range(4)))
   self.assertEqual(sum(not x['reused']for x in results),1);self.assertEqual(c.status()['events'],2)
if __name__=='__main__':unittest.main()
