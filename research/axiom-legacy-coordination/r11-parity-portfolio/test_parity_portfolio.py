import unittest,json
from pathlib import Path
from parity_portfolio import compile_portfolio,parity_steps,local_blocks
from apedp_dyn.vqc_batch_verifier import verify_symbolic_reversible_synthesis

class ParityPortfolio(unittest.TestCase):
 def test_shared_nonidentical_vectors(self):
  # Distinct output vectors overlap heavily; basis and inverse are charged.
  n=8;w=[(0,1,0b11110000),(0,2,0b11100000),(0,3,0b11010000),(1,2,0b10110000),(1,3,0b01110000)]
  f,m,s=parity_steps(n,w,range(4,8));g=[('CCX',a,b,k) for a,b,v in w for k in range(4,8) if v>>k&1];c=f+m+f[::-1]
  self.assertGreater(s['local_weighted_saving'],0);self.assertEqual(verify_symbolic_reversible_synthesis(n,g,c)['status'],'EXACT_SYMBOLIC_REVERSIBLE_PERMUTATION')
 def test_invalid_baseline_refused(self):
  with self.assertRaises(ValueError):compile_portfolio(4,[('CCX',0,1,2)],[])
 def test_noop_preserves_optimal(self):
  r=compile_portfolio(4,[('CCX',0,1,2)],[('CCX',0,1,2)]);self.assertEqual(r['status'],'RETAINED')
 def test_caps_stop_without_result(self):
  r=compile_portfolio(4,[('CCX',0,1,2),('CCX',1,2,3)],[('CCX',0,1,2),('CCX',1,2,3)],work_cap=1);self.assertEqual(r['status'],'BOUNDED_STOP');self.assertNotIn('selected',r)
 def test_actual_archived_artifact(self):
  x=json.loads((Path(__file__).parent/'fixture.json').read_text())['rows'][0];r=compile_portfolio(x['n'],x['source'],x['incumbent']);self.assertEqual(r['status'],'IMPROVED');self.assertLess(r['selected_metrics']['weighted_cost'],r['baseline_metrics']['weighted_cost'])
if __name__=='__main__':unittest.main()
