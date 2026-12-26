import unittest

import numpy as np

from scripts.artcog_online_readout import RidgeReadout


class TestReadout(unittest.TestCase):
    def test_partition_invariance(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(125, 12))
        y = rng.integers(0, 3, 125)
        r = RidgeReadout(12, 3)
        for indices in np.array_split(np.arange(125), 7):
            r.update(x[indices], y[indices])
        ref = np.linalg.solve(np.eye(12) + x.T @ x, x.T @ np.eye(3)[y])
        np.testing.assert_allclose(r.coefficients(), ref, rtol=1e-12, atol=1e-12)
        self.assertEqual(r.count, 125)

    def test_reject_invalid_updates_without_mutation(self):
        r = RidgeReadout(2, 3)
        before = r.gram.copy()
        for x, y in (([[1.0, np.nan]], [0]), ([[1.0]], [0]), ([[1., 2.]], [3]),
                     ([[1., 2.]], [0.5]), ([[1., 2.]], [])):
            with self.assertRaises(ValueError):
                r.update(x, y)
            np.testing.assert_array_equal(r.gram, before)
            self.assertEqual(r.count, 0)

    def test_regularization_bounds(self):
        for v in (0, -1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                RidgeReadout(3, 2, v)


if __name__ == "__main__":
    unittest.main()
