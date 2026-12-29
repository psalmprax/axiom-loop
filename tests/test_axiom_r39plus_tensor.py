"""Independent signed-basis controls for bounded native tensor screens."""
import subprocess,tempfile,unittest
from pathlib import Path
from test_axiom_r39_wire_frame import kmb,signed_action,e
ROOT=Path(__file__).resolve().parents[1]
class TensorScreens(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name)
  for name in ('pairs','affine_tensor','reuse_falsify'):
   # source naming differs for pair scanner only
   file='axiom_r39plus_tensor_pairs.cpp' if name=='pairs' else 'axiom_r39plus_'+name+'.cpp'
   subprocess.run(['g++','-std=c++17','-O2',str(ROOT/'scripts/native'/file),'-o',str(cls.base/name)],check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def scan(self,name,events):
  src=self.base/'in.kmb';dst=self.base/'out.txt';kmb(src,events)
  p=subprocess.run([self.base/name,src,dst],capture_output=True,check=True,text=True)
  return dst.read_text(),p.stderr
 def test_literal_positive_and_phase_branch(self):
  for op in (49,48):
   src=[e(129,cond=0),e(op,0,1,3),e(op,0,2,3),e(1),e(80,3,bit=1)]
   rows,_=self.scan('pairs',src);self.assertEqual(len(rows.splitlines()),1)
   dst=[src[0],e(33,1,2),src[2],e(33,1,2),*src[3:]]
   for x in range(64):
    for c in ((0,0),(1,0),(1,1)):
     for m in ((0,),(1,)):self.assertEqual(signed_action(src,x,c,m),signed_action(dst,x,c,m))
 def test_literal_target_observed_refusal(self):
  src=[e(49,0,1,3),e(32,3,4),e(49,0,2,3)]
  rows,_=self.scan('pairs',src); self.assertEqual(rows,'')
 def test_affine_transport_positive(self):
  src=[e(49,0,1,3),e(33,2,1),e(49,0,1,3),e(33,2,1)]
  rows,log=self.scan('affine_tensor',src); self.assertIn('matches=1',log)
  header,term=rows.splitlines();start,end,old,new,d,*ids=map(int,header.split());self.assertEqual((start,end,old,new),(0,3,2,1))
  a,b,w=[int(z,2) for z in term.split()]
  # Verify polynomial candidate against original on every arbitrary basis state.
  for x in range(64):
   local=sum(((x>>q)&1)<<i for i,q in enumerate(ids));out=x
   if (local&a).bit_count()%2 and (local&b).bit_count()%2:
    out^=sum(((w>>i)&1)<<q for i,q in enumerate(ids))
   self.assertEqual(signed_action(src,x,(0,0),())[0],[(out>>i)&1 for i in range(6)])
 def test_affine_nonlinear_control_refused(self):
  rows,log=self.scan('affine_tensor',[e(49,0,1,3),e(49,3,2,4)]);self.assertEqual(rows,'');self.assertIn('nonlinear=1',log)
if __name__=='__main__':unittest.main()
