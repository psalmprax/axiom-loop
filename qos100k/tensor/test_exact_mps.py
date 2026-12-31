import unittest,random,hashlib
from exact_mps import ExactMPS,ResourceRefusal,ZERO,ONE
from dense_oracle import execute,convert,sample
from backend import ExactMPSBackend

class ExactMPSTests(unittest.TestCase):
 def test_random_exact_dense_amplitudes_and_measurements(self):
  rng=random.Random(310736210);actual=0;refused=0;basis_checks=0;shots=0;gate_counts={}
  for trial in range(120):
   n=2+trial%5;s=ExactMPS(n,max_bond=32,max_bytes=512*1024**2);g=[]
   for _ in range(10):
    op=rng.choice(['H','S','SDG','X','Y','Z','T','TDG','CX','CZ','SWAP']+(['CCX','CCZ']if n>=3 else []));ar=1 if op in ('H','S','SDG','X','Y','Z','T','TDG')else 2 if op in ('CX','CZ','SWAP')else 3;w=rng.sample(range(n),ar)
    fp=s.fingerprint()
    try:s.apply(op,*w)
    except ResourceRefusal:refused+=1;self.assertEqual(fp,s.fingerprint());continue
    g.append([op,*w]);gate_counts[op]=gate_counts.get(op,0)+1
   v,e=execute(n,g);self.assertTrue(s.norm_is_one());actual+=1
   for i,x in enumerate(v):
    self.assertEqual(s.amplitude([(i>>j)&1 for j in range(n)]),convert(x,e),(trial,g,i));basis_checks+=1
   m=list(reversed(range(n)));a=s.sample_z(32,trial,m);b=sample(n,v,32,trial,m);self.assertEqual(a,b);shots+=32
  self.assertGreater(actual,100);self.assertGreater(basis_checks,2000);print('dense exact',actual,'amplitudes',basis_checks,'shots',shots,'refusals',refused,'gates',gate_counts,flush=True)
 def test_entangled_and_collapse(self):
  s=ExactMPS(4,max_bond=8);s.apply('H',0)
  for q in range(3):s.apply('CX',q,q+1)
  self.assertEqual(s.count_entangled_cuts(),3);m=s.measure_z(2,seed=12)['bit'];self.assertEqual(s.sample_z(10,42),[bytes([m]*4)]*10)
 def test_fail_closed_bond_cap_and_guard(self):
  s=ExactMPS(5,max_bond=2);s.apply('H',0);s.apply('CX',0,4);f=s.fingerprint()
  for op,q in [('CZ',(0,1)),('SWAP',(0,4)),('M',(0,)),('CCX',(0,0,1))]:
   with self.assertRaises(ResourceRefusal):s.apply(op,*q)
   self.assertEqual(f,s.fingerprint())
 def test_os_contract_small_dense_and_large_monomial(self):
  be=ExactMPSBackend(max_bond=8,max_qubits=100000)
  c=dict(version='qos.circuit.v1',qubits=4,gates=[['H',0],['H',2],['T',2],['CCX',0,2,3],['CZ',1,3],['H',1]],measure=[3,0,2]);r=be.execute(c,32,17);self.assertTrue(be.verify(c,32,17,r)['passed']);bad=dict(r,measurement_sha256='0'*64);self.assertFalse(be.verify(c,32,17,bad)['passed'])
  n=48;c=dict(version='qos.circuit.v1',qubits=n,gates=[['H',q]for q in range(n)]+[['T',q]for q in range(2,n,3)]+[['CCX',q,q+1,q+2]for q in range(0,n-2,3)]+[['CZ',q,q+1]for q in range(n-1)],measure=list(range(n)));r=be.execute(c,3,18);self.assertTrue(be.verify(c,3,18,r)['passed']);c['gates'].append(['H',12]);r=be.execute(c,1,18);self.assertFalse(be.verify(c,1,18,r)['passed'])
if __name__=='__main__':unittest.main()
