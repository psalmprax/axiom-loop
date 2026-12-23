import unittest
import numpy as np
from axiom_loop.investigation.predictive_queries import (
    describe, observation, fit_target, gradients, pretrain, softmax, relative_update, compare)


class PredictorTests(unittest.TestCase):
    def test_views(self):
        beam = [(i,) for i in range(8)]
        answers = [[i%3] for i in range(8)]
        self.assertTrue(np.allclose(describe(beam, [[3]]), describe(beam[::-1], [[3]])))
        self.assertTrue(np.array_equal(observation(answers), observation(answers[::-1])))
        with self.assertRaises(ValueError):
            fit_target(np.ones((100, 18)))
        with self.assertRaises(ValueError):
            describe(beam, [[]])

    def test_derivatives(self):
        rng = np.random.default_rng(563)
        x, target, w, b, v = (rng.normal(size=s) for s in [(4, 3), (4, 2), (3, 5), (5,), (5, 2)])
        def loss():
            return np.sum((np.tanh(x@w+b)@v-target)**2)/8
        for param, g in zip([w, b, v], gradients(x, target, w, b, v)):
            for idx in np.ndindex(param.shape):
                param[idx] += 1e-6
                plus = loss()
                param[idx] -= 2e-6
                minus = loss()
                param[idx] += 1e-6
                self.assertAlmostEqual(g[idx], (plus-minus)/2e-6, places=6)

    def test_whitening_and_learning(self):
        rng = np.random.default_rng(254)
        x = rng.normal(size=(64, 12, 8))
        y = x@rng.normal(size=(8, 10))
        model = pretrain(x, y, 101)
        z = model.targets(y).reshape(-1, 6)
        np.testing.assert_allclose(z.T@z/len(z), np.eye(6), atol=1e-10)
        self.assertLess(model.stats(x, y)['mse'], .5)
        self.assertTrue(np.isfinite(model.encode(2*x)).all())

    def test_credit_and_clipping(self):
        z = np.array([[[0.], [1.]]])
        w = np.zeros(1)
        prob = softmax(z@w)
        actions = np.array([[0, 1]])
        for mode in ('rloo', 'group'):
            update = relative_update(z, w, prob, prob, actions, np.array([[0, 1]]), mode)
            self.assertGreater(float(update[0]), 0)
            flat = relative_update(z, w, prob, prob, actions, np.ones((1, 2)), mode)
            self.assertEqual(float(flat[0]), 0)
        high = np.array([3.])
        clipped = relative_update(z, high, softmax(z@high), prob, actions, np.array([[0, 1]]), 'group')
        self.assertAlmostEqual(float(clipped[0]), 0)

    def test_shared_checkpoint(self):
        rng = np.random.default_rng(1)
        z = rng.normal(size=(64, 12, 6))
        utility = rng.integers(1, 9, size=(64, 12))
        reward = rng.integers(0, 2, size=(64, 12))
        models, ledger = compare(z, utility, reward, 9)
        self.assertEqual({r['sampled_rewards'] for r in ledger.values()}, {64*8*5})
        self.assertEqual(set(models), {'start', 'sft', 'rloo', 'group'})
        frozen, _ = compare(z, utility, reward, 9, passes=0)
        for w in frozen.values():
            np.testing.assert_array_equal(w, models['start'])


class EarlyStopping(unittest.TestCase):
    def test_perfect_and_canonical(self):
        from axiom_loop.investigation.predictive_queries import select_probe
        beam = list(range(8))
        calls = []
        def execute(i, n):
            calls.append(i)
            return [i%n]
        pick, answers, used = select_probe(beam, [2, 8, 3], [0, 9, 0], execute)
        self.assertEqual((pick, used, len(calls)), (1, 8, 8))
        self.assertEqual(answers, [[i] for i in beam])
        pick, _, used = select_probe(beam, [3, 3, 1], [1, 2, 3], execute)
        self.assertEqual(pick, 0)
        self.assertLessEqual(used, 24)

    def test_against_exhaustive(self):
        from axiom_loop.investigation.predictive_queries import select_probe
        rng = np.random.default_rng(1168)
        for _ in range(250):
            table = rng.integers(0, 10, (12, 8))
            pick, answers, used = select_probe(list(range(8)), list(range(12)), rng.normal(size=12),
                                               lambda p, q: [int(table[q, p])])
            counts = [len(set(r)) for r in table]
            self.assertEqual(counts[pick], max(counts))
            if max(counts) != 8:
                self.assertEqual(pick, counts.index(max(counts)))
            self.assertEqual(answers, [[int(v)] for v in table[pick]])
            self.assertLessEqual(used, 96)
