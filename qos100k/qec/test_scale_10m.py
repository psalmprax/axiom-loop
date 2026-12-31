import unittest,json
from pathlib import Path
from fractions import Fraction
import numpy as np
from fullwidth_css import lut,reduce_level
from fullwidth_10m_compressed import sparse_reduce

class ScaleTests(unittest.TestCase):
    def test_sparse_dense_exact(self):
        rng=np.random.default_rng(991);table=lut()
        for n in (1,5,120,1000):
            for divisor in (1,3,7):
                dense=np.where(rng.integers(divisor,size=(n,7,7))==0,rng.integers(1,4,size=(n,7,7)),0).astype(np.uint8)
                pos=np.flatnonzero(dense.flatten());es=dense.flatten()[pos]
                p,e=sparse_reduce(pos,es,table);p,e=sparse_reduce(p,e,table)
                reconstructed=np.zeros(n,np.uint8);reconstructed[p]=e
                expected=reduce_level(reduce_level(dense,table),table)
                np.testing.assert_array_equal(reconstructed,expected)
    def test_admissions(self):
        r=json.loads(Path(__file__).with_name('scale_10m_receipt.json').read_text())
        rows={x['d']:x for x in r['graph_rows'] if x['basis']=='z'}
        self.assertGreater(Fraction(rows[13]['both_bases_union_upper']),Fraction(1,2000))
        self.assertLess(Fraction(rows[15]['both_bases_union_upper']),Fraction(1,2000))
        self.assertEqual(rows[15]['physical_for_10m'],4_490_000_000)
        self.assertFalse(r['css_rows'][1]['joint_meets_0_05_percent'])
        self.assertTrue(r['css_rows'][2]['joint_meets_0_05_percent'])

if __name__=='__main__':unittest.main()
