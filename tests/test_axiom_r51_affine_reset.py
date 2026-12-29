"""Signed channel verification on the original Kickmix simulator."""
from pathlib import Path
import shutil,subprocess,tempfile,sys,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
class TestReset(unittest.TestCase):
 def test_guarded_and_unguarded(self):
  try:import kickmix as km;import numpy as np
  except ImportError:self.skipTest('original Kickmix required')
  from axiom_r51_affine_reset_emit import emit
  compiler=shutil.which('g++')
  if not compiler:self.skipTest('g++ required')
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);exe=p/'scan';subprocess.run([compiler,'-O2','-std=c++17',str(ROOT/'scripts/native/axiom_r51_guarded_result_reset.cpp'),'-o',str(exe)],check=True)
   reg='APPEND_TO_REGISTER q0 r0\nAPPEND_TO_REGISTER q1 r0\nAPPEND_TO_REGISTER q2 r0\nREGISTER r0\n'
   for guarded in (False,True):
    g=' if b0' if guarded else '';src=p/f'{guarded}.kmb';out=p/f'{guarded}-out.kmb';proof=p/'proof.tsv'
    # First CCX unconditional; second under a classical guard. On active
    # branches target becomes q2; on inactive branches it retains q2^q0*q1.
    c=km.Circuit(reg+'CX q2 q3\nCCX q0 q1 q3\nZ q3\nCCX q0 q1 q3'+g+'\nCX q2 q3\n');c.to_file(src,format='kmb')
    subprocess.run([str(exe),str(src),str(proof)],check=True,capture_output=True);r=emit(src,out,proof);self.assertEqual(r['resets'],1)
    results=[]
    for path in (src,out):
     c=km.Circuit.from_file(path,format='kmb');sim=km.Simulator(batch_size=64,seed=510,counting_operations=True);sim.use_same_registers_as(c);x=np.array([[(v>>i)&1 for v in range(64)]for i in range(3)],bool);sim.write_across_shots(km.array([km.q(i) for i in range(3)]),x)
     if guarded:
      enable=np.array([v>>3&1 for v in range(64)],bool);sim.write_across_shots(km.array([km.b(0)]),enable[None,:])
     else:enable=np.ones(64,bool)
     sim.do(c);self.assertTrue(np.array_equal(sim.read_across_shots(km.array([km.q(i) for i in range(3)])),x));self.assertTrue(np.array_equal(sim.read_across_shots(km.array([km.q(3)]))[0],~enable&(x[0]&x[1])));self.assertTrue(np.array_equal(sim.read_phase_flipped_across_shots(),x[2]^(x[0]&x[1])));results.append(int(sim.operation_statistics().num_toffoli_like))
    self.assertEqual(results,[96 if guarded else 128,64])
if __name__=='__main__':unittest.main()
