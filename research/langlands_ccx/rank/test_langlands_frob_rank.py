import json,unittest
from pathlib import Path
try:from . import langlands_frob_rank as f
except ImportError:import langlands_frob_rank as f
class FrobeniusRankTests(unittest.TestCase):
 def test_orbit_partition_trace_pairing(self):
  b,s=f.orbits();self.assertEqual((len(b),len(s)),(335,16));self.assertEqual(sum(map(len,b+s)),4095)
  self.assertEqual(len({f.mask(a)for a in range(4096)}),4096)
  for a in range(0,4096,29):
   for x in range(0,4096,71):self.assertEqual(f.tr(f.mul(a,x)),f.tr(f.mul(f.mul(a,a),f.mul(x,x))))
 def test_normal_target_and_proper_mask_span(self):
  big,small=f.orbits();S=f.basis([f.matrix(f.mask(a))for o in small for a in o]);self.assertEqual(len(S),28)
  h=next(o[0]for o in big if len(f.basis(o))==12);self.assertEqual(h,2050);self.assertEqual(len(f.basis([f.rem(S,f.target(a))for a in f.orbit(h)])),12)
 def test_45_term_native_dirty_oracle_and_tamper(self):
  # The exact basis witness selected by the real exhaustive search. Verify
  # independently rather than trusting its reported proof or cost.
  big,small=f.orbits();shorts=[a for o in small for a in o];u=[a for i in [68,92,262]for a in big[i]]+[shorts[i]for i in range(45,54)];B=f.basis([f.matrix(f.mask(a))for a in u]);self.assertEqual(len(B),45)
  inv={f.mask(a):a for a in range(4096)};co=[f.solve(B,f.target(inv[1<<i]))for i in range(12)];self.assertNotIn(None,co)
  t=[[f.mask(a),f.mask(a),sum((z>>j&1)<<i for i,z in enumerate(co))]for j,a in enumerate(u)];self.assertTrue(all(z[2]for z in t));g=f.make_gates(t);T=[[f.independently_mul(1<<i,1<<j)for j in range(12)]for i in range(12)];self.assertEqual(f.anf(g),f.expected(T));self.assertNotEqual(f.anf(g[1:]),f.expected(T));self.assertEqual(sum(x[0]=='CCX'for x in g),45)
if __name__=='__main__':unittest.main()
