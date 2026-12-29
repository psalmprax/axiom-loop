"""Original simulator checks of actual KMB retained-product positive/negative controls."""
from pathlib import Path
import shutil,subprocess,tempfile,sys,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))

class TestRetention(unittest.TestCase):
 def test_literal_positive_and_touched_host_negative(self):
  try:
   import kickmix as km
   import numpy as np
  except ImportError:self.skipTest('original Kickmix and NumPy required')
  from axiom_r50_retain_emit import emit
  compiler=shutil.which('g++')
  if not compiler:self.skipTest('g++ unavailable')
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);occ=p/'occ';retain=p/'retain'
   for name,out in [('classical_occupancy',occ),('product_retention',retain)]:
    subprocess.run([compiler,'-std=c++17','-O2',str(ROOT/f'scripts/native/axiom_r50_{name}.cpp'),'-o',str(out)],check=True)
   reg='APPEND_TO_REGISTER q0 r0\nAPPEND_TO_REGISTER q1 r0\nREGISTER r0\n'
   for touched in (False,True):
    circuit=km.Circuit(reg+'CCX q0 q1 q2\nX q4\n'+('X q3\nX q3\n' if touched else '')+'CCX q0 q1 q2\nX q4\n')
    source=p/f'{touched}.kmb';circuit.to_file(source,format='kmb');windows=p/'windows.tsv';proof=p/'proof.tsv'
    subprocess.run([str(occ),str(source),str(windows)],check=True,capture_output=True)
    subprocess.run([str(retain),str(source),str(windows),str(proof)],check=True,capture_output=True)
    if touched:
     self.assertEqual(proof.read_text(),'');continue
    candidate=p/'retained.kmb';r=emit(source,candidate,proof);self.assertEqual(r['pairs'],1)
    ts=[]
    for path in (source,candidate):
     c=km.Circuit.from_file(path,format='kmb');sim=km.Simulator(batch_size=64,seed=50,counting_operations=True);sim.use_same_registers_as(c)
     inp=np.array([[(i>>k)&1 for i in range(64)] for k in range(2)],bool);sim.write_across_shots(km.array([km.q(0),km.q(1)]),inp);sim.do(c)
     out=sim.read_across_shots(km.array([km.q(i) for i in range(5)]));phase=sim.read_phase_flipped_across_shots()
     self.assertTrue(np.array_equal(out[:2],inp));self.assertFalse(out[2:].any());self.assertFalse(phase.any());ts.append(int(sim.operation_statistics().num_toffoli_like))
    self.assertEqual(ts,[128,64])

if __name__=='__main__': unittest.main()
