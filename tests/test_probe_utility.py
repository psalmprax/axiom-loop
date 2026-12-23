import unittest
import numpy as np
from axiom_loop.investigation.probe_utility import diversity, utility_head
from axiom_loop.investigation.predictive_queries import select_probe, softmax
from axiom_loop.research.verify import execute


class UtilityTests(unittest.TestCase):
    def test_order_and_coverage(self):
        queries = [[0, 0, 0, 0], [-4, 1, 2, -3], [3]]
        scores = diversity(queries)
        self.assertGreater(scores[1], scores[0])
        self.assertEqual(scores[::-1], diversity(queries[::-1]))
        beam = [(i,) for i in range(8)]
        pick, answers, calls = select_probe(beam, queries, scores, execute)
        expected = [len(set(tuple(execute(p, q)) for p in beam)) for q in queries]
        self.assertEqual(expected[pick], max(expected))
        self.assertEqual(answers, [execute(p, queries[pick]) for p in beam])
        self.assertLessEqual(calls, len(queries)*len(beam))

    def test_gradient(self):
        rng = np.random.default_rng(384)
        z = rng.normal(size=(64, 12, 6))
        counts = rng.integers(1, 9, (64, 12))
        target = (counts == 8).astype(float)+counts/32
        def value(w):
            return np.mean(np.sum(softmax(z@w)*target, axis=1))
        actual = utility_head(z, counts, steps=1)
        for k in range(6):
            dx = np.eye(6)[k]*1e-5
            self.assertAlmostEqual(actual[k], (value(dx)-value(-dx))/2e-5, places=8)
        self.assertGreater(value(utility_head(z, counts)), value(np.zeros(6)))

    def test_flat_and_invalid(self):
        z = np.zeros((2, 4, 8))
        y = np.ones((2, 4), dtype=int)
        np.testing.assert_array_equal(utility_head(z, y), np.zeros(8))
        for bad in (y*9, y*0, y*.1, y[:, :-1]):
            with self.assertRaises(ValueError):
                utility_head(z, bad)
        with self.assertRaises(ValueError):
            utility_head(z+np.nan, y)
