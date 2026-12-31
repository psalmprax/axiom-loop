"""Public algebra and fail-closed private R5 native component receipt checks."""
import copy,json,os,tempfile,unittest
from pathlib import Path
try:
 from axiom_loop.nexus.quantum_r5 import check_receipt
except ModuleNotFoundError:
 from quantum_r5 import check_receipt
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&4096:a^=0x1053
 return z
def power(a,n):
 y=1
 while n:
  if n&1:y=gf(y,a)
  a=gf(a,a);n>>=1
 return y
class QuantumR5Tests(unittest.TestCase):
 def test_both_endpoint_inverse_identities(self):
  import random
  rng=random.Random(310531)
  cs=[2048^gf(2*j,2*j)^(2*j)for j in range(17)]
  seq=[0]+[j for j in range(1,17)for _ in range(2)]
  for mode in ('A','B'):
   count=0
   for trial in range(128):
    p=[rng.randrange(4096)for k in range(32)];n0=rng.randrange(4096);n,d=n0,1
    for j in range(32):
     k=cs[seq[j]] if mode=='A'else 1
     n,d=gf(d^gf(p[j],n),power(k,4094)),n
    if not n:continue
    u,v=1,gf(d,power(n,4094))
    for j in reversed(range(32)):
     k=cs[seq[j]]if mode=='A'else 1
     u,v=v,gf(k,u)^gf(p[j],v)
    self.assertEqual(gf(v,n),1);self.assertEqual(gf(u,n),n0);count+=1
   self.assertGreaterEqual(count,125)
 def test_naive_scan_accounting_and_slot_budget(self):
  self.assertEqual(14332+2*3352+4095*(2*4032+1672),39889956)
  self.assertEqual(14332+2*2974+4095*(2*4032+908),36760620)
  self.assertEqual((71+2)*12+2,878)
  self.assertEqual(887-878,9);self.assertEqual(889-878,11)
 def test_fail_closed_scope(self):
  with tempfile.TemporaryDirectory()as d:
   r={"passed":True,"width":887,"admitted":False,"complete_decoder":True}
   with self.assertRaisesRegex(ValueError,"escaped scope"):check_receipt(r,Path(d),887)
   r["complete_decoder"]=False;r["total_lanes"]=11075
   with self.assertRaisesRegex(ValueError,"coverage differs"):check_receipt(r,Path(d),887)
 @unittest.skipUnless(os.environ.get("NEXUS_R5_QUANTUM_OUTPUT"),"private run not supplied")
 def test_receipt_hmr_and_cost_tamper(self):
  root=Path(os.environ["NEXUS_R5_QUANTUM_OUTPUT"])
  for width in (887,889):
   out=root/str(width);r=json.loads((out/"amplitude-r5-receipt.json").read_bytes());check_receipt(r,out,width)
   bad=copy.deepcopy(r);bad["rows"][0]["phase_errors"]=1
   with self.assertRaisesRegex(ValueError,"signed replay failed"):check_receipt(bad,out,width)
   bad=copy.deepcopy(r);bad["cost"][0]["roundtrip_T"]-=1
   with self.assertRaisesRegex(ValueError,"commitment"):check_receipt(bad,out,width)
   if width==889:
    bad=copy.deepcopy(r);bad["inverse_omitted_hmr_detected"]=0
    with self.assertRaisesRegex(ValueError,"phase debt"):check_receipt(bad,out,width)
if __name__=="__main__":unittest.main()
