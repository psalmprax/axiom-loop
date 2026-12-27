import unittest,json
from pathlib import Path
import numpy as np
from zeta_experiment import sieve,psi_table,auc,explicit
P=Path(__file__).parent
class Tests(unittest.TestCase):
 def test_sieve_prime_powers(self):
    p=sieve(25);self.assertEqual(np.flatnonzero(p).tolist(),[2,3,5,7,11,13,17,19,23]);psi=psi_table(25,p)
    self.assertAlmostEqual(psi[8]-psi[7],np.log(2));self.assertAlmostEqual(psi[9]-psi[8],np.log(3))
 def test_auc_ties(self):
    self.assertAlmostEqual(auc([0,1,1,0],[1,1,1,1]),.5)
    self.assertAlmostEqual(auc([0,0,1,1],[0,1,2,3]),1.)
 def test_frozen_finite_spectrum(self):
    d=json.loads((P/'receipt.json').read_text());g=d['computed_zero_heights'];self.assertEqual(len(g),36)
    self.assertTrue(all(b>a for a,b in zip(g,g[1:])))
    self.assertTrue(all(r['zeta_aggregate']['rmse']<r['aggregate_baseline']['rmse'] for r in d['prime_results']))
    self.assertLess(d['phase_summary']['mean_abs_zeta'],d['phase_summary']['mean_null'])
 def test_overlap(self):
    d=json.loads((P/'overlap-receipt.json').read_text());self.assertLess(d['max_absolute_count_reconstruction_error'],1e-10)
    self.assertEqual(d['normalized_amplitude_reconstruction_queries'],512)
if __name__=='__main__':unittest.main()
