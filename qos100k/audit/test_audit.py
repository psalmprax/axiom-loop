import copy,hashlib,math,unittest
import numpy as np
from oracle import *
from verify import *
def ghz(n=8,kind="GHZ_Z"):
 g=[["H",0]]+[["CX",i-1,i]for i in range(1,n)]
 if kind=="GHZ_X":g += [["H",i]for i in range(n)]
 return dict(version="qos.circuit.v1",qubits=n,gates=g,measure=list(range(n)))
def fake_executor(mode="balanced",tamper=None):
 def f(c,n,seed,observer):
  w=c["qubits"];data=np.zeros((n,w),np.uint8)
  if mode=="balanced":data[::2,:]=1
  if mode=="single_error":data[::2,:]=1;data[0,0]^=1
  packed=np.packbits(data,axis=1,bitorder="little")
  if mode=="short":packed=packed[:-1]
  if mode=="overshoot":packed=np.concatenate([packed,packed[:1]])
  if mode=="padding":packed[0,-1]|=128
  observer(packed)
  d=dict(circuit_sha256=sha(c),qubits=w,shots=n,seed=seed,measurement_count_per_shot=w,gate_count=len(c["gates"])+w,toffoli_count=0,measurement_sha256=hashlib.sha256(packed.tobytes()).hexdigest(),total_measured_ones=int(data.sum()))
  if tamper:d.update(tamper)
  return d
 return f

class AuditTests(unittest.TestCase):
 def test_cp(self):
  self.assertAlmostEqual(cp_upper(0,8192,.025),0.0004502012967086841,18)
  self.assertTrue(cp_result(0,8192,2)['strictly_below_target'])
  self.assertFalse(cp_result(0,100,2)['strictly_below_target'])
  self.assertFalse(cp_result(1,8192,2)['strictly_below_target'])
  for k,n in [(0,0),(-1,8192),(True,8192),(8193,8192),(0,True)]:
   with self.assertRaises(AuditError):cp_upper(k,n)
 def test_allocation_and_disconnection(self):
  c=ghz();c["gates"]=[["I",i]for i in range(8)]
  with self.assertRaises(AuditError):ghz_structure(c,"GHZ_Z",8)
  c=ghz();c["gates"][-1]=["CX",0,1]
  with self.assertRaises(AuditError):ghz_structure(c,"GHZ_Z",8)
  c=ghz();c["measure"][-1]=0
  with self.assertRaises(AuditError):ghz_structure(c,"GHZ_Z",8)
  c=ghz();c["gates"][-1]=["CCX",0,1,7]
  with self.assertRaises(AuditError):ghz_structure(c,"GHZ_Z",8)
 def test_good_invariant_control(self):
  # Test-double only: balanced deterministic rows verify parser and metric,
  # not actual backend execution; actual native runs are separate receipts.
  r=verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor(),width_required=8)
  self.assertTrue(r['passed'])
 def test_zero_fabrication_rejected(self):
  r=verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor("zero"),width_required=8)
  self.assertFalse(r['passed']);self.assertTrue(r['observations']['distribution_anomaly'])
  c=ghz(64,"GHZ_X");r=verify_ghz(c,"GHZ_X",8192,123,fake_executor("zero"),width_required=64)
  self.assertFalse(r['passed'])
 def test_untrusted_executor_rejected(self):
  with self.assertRaises(AuditError):verify_pinned_ghz(ghz(),"GHZ_Z",8192,123,fake_executor(),width_required=8)
 def test_single_fault(self):
  r=verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor("single_error"),width_required=8)
  self.assertEqual(r['observations']['logical_invariant_failures'],1);self.assertFalse(r['passed'])
 def test_receipt_mismatch(self):
  for key,val in [("shots",1),("qubits",100000),("toffoli_count",1),("measurement_sha256","0"*64),("seed",999),("circuit_sha256","0"*64),("gate_count",0),("total_measured_ones",0)]:
   with self.assertRaises(AuditError):verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor(tamper={key:val}),width_required=8)
  with self.assertRaises(AuditError):verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor(),{"forged":True},width_required=8)
 def test_malformed_stream(self):
  for mode in ["short","overshoot"]:
   with self.assertRaises(AuditError):verify_ghz(ghz(),"GHZ_Z",8192,123,fake_executor(mode),width_required=8)
  with self.assertRaises(AuditError):verify_ghz(ghz(7),"GHZ_Z",8192,123,fake_executor("padding"),width_required=7)
 def test_family(self):
  cases=[dict(kind=k,circuit=ghz(kind=k),shots=8192,seed=1)for k in ["GHZ_Z","GHZ_X"]]
  with self.assertRaises(AuditError):verify_two_ghz(cases,fake_executor(),width_required=8)
 def test_nonclifford_fail_closed(self):
  with self.assertRaises(AuditError):clifford_expectation(3,[["H",0],["CCX",0,1,2]],[(0,"X")])
  q=clifford_expectation(3,[["CCX",0,1,2]],[(0,"Z")]);self.assertEqual(q.ideal,1)
  with self.assertRaises(AuditError):dense_crosscheck(2,[["H",0]])
  with self.assertRaises(AuditError):dense_crosscheck(2,[["H",0]],np.array([1,0,0,0]))
 def test_dense_y_and_ccx(self):
  a=dense_state(3,[["H",0],["S",0],["X",1],["CCX",0,1,2]])
  self.assertAlmostEqual(abs(a[2]),2**-.5)
  self.assertAlmostEqual(a[7].imag,2**-.5)
  self.assertAlmostEqual(dense_expectation(a,[(0,"Y"),(2,"X")],3),1)
 def test_noise_formula_and_scope(self):
  gates=[["H",0],["CX",0,1]]
  noise={"type":"independent_pauli_after_gate","location":"participating_wires","x":"0.001","y":"0","z":"0"}
  zz=clifford_expectation(2,gates,[(0,"Z"),(1,"Z")],noise)
  self.assertEqual(zz.ideal,1)
  # After H preceding CX, ZZ backpropagates to Z on target only;
  # the two post-CX independent bit flips disturb parity.
  self.assertEqual(zz.noise_x_anticommutes,2)
  self.assertAlmostEqual(zz.modeled_flip_probability,2*.001*(1-.001),15)
  zero=clifford_expectation(2,gates,[(0,"Z")],noise)
  self.assertEqual(zero.ideal,0);self.assertIsNone(zero.modeled_flip_probability)
  with self.assertRaises(AuditError):clifford_expectation(2,gates,[(0,"Z")],{"type":"unknown"})
 def test_measurement_ir_reject(self):
  c=ghz();c["gates"].insert(1,["M",0])
  with self.assertRaises(AuditError):circuit_ir(c)
  self.assertEqual(resource_metrics(100000,[("H",0)])["touched_wires"],1)
  self.assertEqual(resource_metrics(100000,[("H",0)])["largest_connected_component"],1)
if __name__=="__main__":unittest.main()
