"""Independent branchwise negative controls for exact classical cleanup."""
import itertools,random,subprocess,tempfile,unittest
from pathlib import Path
from test_axiom_r39_wire_frame import kmb,e

def signed_action(events,x,cl,result_stream):
 q=[(x>>j)&1 for j in range(6)];c=list(cl);phase=1;guards=[True];m=0
 for op,qs,bit,cond in events:
  b=op&127;active=guards[-1] and (cond is None or bool(c[cond]))
  if op==129:guards.append(active);continue
  if op==1:guards.pop();continue
  if not active:continue
  if b==0:phase=-phase
  elif b in (16,32,48):
   if all(q[j] for j in qs):phase=-phase
  elif b in (17,33,49):
   if all(q[j] for j in qs[:-1]):q[qs[-1]]^=1
  elif b in (64,65,66):c[bit]=0 if b==64 else 1 if b==65 else c[bit]^1
  elif b==80:
   r=result_stream[m];m+=1
   if r and q[qs[0]]:phase=-phase
   q[qs[0]]=0;c[bit]=r
  else:raise AssertionError(b)
 return q,c,phase,m
ROOT=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.p=Path(cls.tmp.name)
  for tag in ('classical','verify'):
   subprocess.run(['g++','-O2','-std=c++17',str(ROOT/'scripts/native'/f'axiom_r39plus_dead_{tag}.cpp'),'-o',str(cls.p/tag)],check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def run_mask(self,events,mask=None):
  p=self.p;src=p/'src';kmb(src,events)
  if mask is None:subprocess.run([str(p/'classical'),str(src),str(p/'mask')],check=True,capture_output=True)
  else:(p/'mask').write_bytes(bytes(mask))
  result=subprocess.run([str(p/'verify'),str(src),str(p/'mask'),str(p/'patch')],capture_output=True)
  return result,list((p/'mask').read_bytes())
 def test_random_branchwise(self):
  r=random.Random(9217)
  def fragment(depth):
   out=[]
   for _ in range(10):
    op=r.choice([0,64,65,66,194,144,161,129] if depth<2 else [64,65,66,194,144,161])
    if op==129:out += [e(129,cond=r.randrange(2))]+fragment(depth+1)+[e(1)]
    elif op in (64,65,66,194):out.append(e(op,bit=r.randrange(2),cond=r.randrange(2) if op&128 else None))
    elif op==144:out.append(e(op,r.randrange(6),cond=r.randrange(2)))
    elif op==161:out.append(e(op,*r.sample(range(6),2),cond=r.randrange(2)))
    else:out.append(e(0))
   return out
  for _ in range(12):
   events=fragment(0)+[e(80,0,bit=1),e(144,1,cond=1),e(65,bit=0)]
   res,mask=self.run_mask(events);self.assertEqual(res.returncode,0,res.stderr)
   output=[v for i,v in enumerate(events) if not mask[i]]
   for x,c,m in itertools.product(range(64),itertools.product(range(2),repeat=2),range(2)):
    q,_,phase,n=signed_action(events,x,c,[m]);qq,_,pp,nn=signed_action(output,x,c,[m]);self.assertEqual((q,phase,n),(qq,pp,nn))
 def test_bad_mask_refused(self):
  for events,mask in [([e(65,bit=0),e(144,1,cond=0)],[1,0]),([e(80,0,bit=0)],[1]),([e(0)],[1]),([e(129,cond=0),e(144,1,cond=1),e(1)],[1,0,1]),([e(129,cond=0),e(1)],[1,0])]:
   res,_=self.run_mask(events,mask);self.assertNotEqual(res.returncode,0)
if __name__=='__main__':unittest.main()
