"""Public algebra and fail-closed native local receipt tests."""
import json,os,tempfile,unittest,copy
from pathlib import Path
try:from axiom_loop.nexus.quantum_r6 import check_receipt
except ModuleNotFoundError:from quantum_r6 import check_receipt
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&4096:a^=0x1053
 return z
def powf(a,n):
 y=1
 while n:
  if n&1:y=gf(y,a)
  a=gf(a,a);n>>=1
 return y
class R6(unittest.TestCase):
 def test_balanced_scalar_identity(self):
  import random
  rng=random.Random(310631)
  for _ in range(512):
   a=rng.randrange(1,4096);x=rng.randrange(4096);y=rng.randrange(4096);ai=powf(a,4094)
   def S(x,y):
    x^=gf(a,y);y^=gf(ai,x);x^=gf(a,y);return x,y
   X,Y=S(x,y);Y=powf(Y,2048);X,Y=S(X,Y);X=gf(X,X)
   self.assertEqual((X,Y),(gf(a,x),y))
 def test_scope_and_cost(self):
  self.assertEqual((71+2)*12+2,878)
  self.assertEqual(2*1798955+27740,3625650)
  self.assertEqual(2*666859+26228,1359946)
  with tempfile.TemporaryDirectory()as d:
   r={"passed":True,"width":887,"admitted":False,"complete_decoder":True,"lanes":1824}
   with self.assertRaises(ValueError):check_receipt(r,Path(d),887)
 @unittest.skipUnless(os.environ.get("NEXUS_R6_QUANTUM_OUTPUT"),"private run not supplied")
 def test_private_receipts(self):
  base=Path(os.environ["NEXUS_R6_QUANTUM_OUTPUT"])
  for w in (887,889):
   out=base/str(w);r=json.loads((out/"local-head-r6-receipt.json").read_bytes());check_receipt(r,out,w)
   bad=copy.deepcopy(r);bad["rows"][0]["phase_errors"]=1
   with self.assertRaises(ValueError):check_receipt(bad,out,w)
if __name__=="__main__":unittest.main()
