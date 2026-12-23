import unittest
from unittest.mock import patch
import numpy as np
from axiom_loop.investigation import feedback_search as f
from axiom_loop.investigation.feedback_training import train


class Feedback(unittest.TestCase):
    def test_questions(self):
        # The two programs agree on the visible rows. Reversing versus sorting
        # can be separated by one unseen label.
        xs, ys = [[2, 1], [4, 3]], [[1, 2], [3, 4]]
        ps = [(0,), (1,), (2,)]
        self.assertIsNone(f.distinguish(ps, xs, ys)['answer'])
        result = f.distinguish(ps, xs, ys, observe=sorted, budget=1)
        self.assertEqual(result['answer'], (1,))
        self.assertEqual(len(result['queries']), 1)
        with self.assertRaises(ValueError):
            f.distinguish(ps, xs, ys, observe=lambda q: [float('nan')])
        self.assertEqual(f.distinguish(ps, xs, ys, observe=lambda q: [])['status'], 'no_fit')
        self.assertEqual(f.distinguish(ps, xs, ys, observe=sorted, budget=0)['status'], 'ambiguous')

    def test_ambiguity_and_restart(self):
        r = f.distinguish([(0,), (0, 0, 0)], [[1, 2]], [[2, 1]], observe=sorted)
        self.assertEqual((r['status'], r['queries']), ('ambiguous', []))
        with patch.object(f, 'beam', side_effect=[([(0,), (1,)], 4), ([(14,)], 7)]) as mocked:
            r = f.solve([[1]], [[1]], observe=lambda q: q[:2], budget=1)
            self.assertEqual((r['answer'], r['steps']), ((14,), 11))
            self.assertEqual(len(mocked.call_args.args[0]), 2)
            self.assertEqual(len(r['queries']), 1)

    def test_objective(self):
        xs = [[3, 1, 2], [-3, 3, 0], [1, 3, 2]]
        ys = [[3*x+1 for x in q] for q in xs]
        answers, trials = f.beam(xs, ys, width=1, depth=2, backward=1)
        self.assertIn((5, 2), answers)
        self.assertGreater(trials, 24)
        for word in answers:
            self.assertEqual([f.execute(word, q) for q in xs], ys)
        for kwargs in (dict(width=0), dict(depth=26), dict(backward=6)):
            with self.assertRaises(ValueError):
                f.beam(xs, ys, **kwargs)

    def test_affine(self):
        word = f.complete(((2, 3),), ((-11, -17),), 5)
        self.assertEqual(f.execute(word, [2, 3]), [-11, -17])
        self.assertIsNone(f.complete(((1, 1),), ((2, 3),), 10))
        self.assertIsNone(f.complete(((2, 4),), ((3, 4),), 10))
        self.assertIsNone(f.complete(((1,),), ((10**9+1,),), 10))

    def test_inverse(self):
        goal = ((-1, 0, 1), (2, 3), ())
        endings, _ = f.endings(goal, 3)
        for start, suffix in endings.items():
            self.assertEqual([f.execute(suffix, q) for q in start], list(map(list, goal)))

    def test_training(self):
        xs = [[3, 1, 2], [-3, 3, 0], [1, 3, 2], [2, 3, 5], [2, -4, 8]]
        tasks = [(xs, p, [[5, 3, 1]]) for p in ((2, 18, 3), (0, 1, 4), (8, 3, 7))]
        models, stats = train(tasks, 7, width=3)
        self.assertGreater(stats['mixed'], 0)
        self.assertFalse(np.shares_memory(models['post'].weights, models['rl'].weights))
        for rank in models.values():
            self.assertTrue(np.isfinite(rank.weights).all())

    def test_reserved_groups(self):
        groups = [((op,), ((i,),)) for i, op in enumerate((0, 0, 0, 1, 1, 2))]
        self.assertEqual(f.keep(list(range(6)), groups, 4, True), [0, 1, 3, 5])

    def test_challenge(self):
        r = f.challenge([(0,)], [[2, 1]], [[1, 2]], observe=sorted, budget=2)
        self.assertEqual(r['provisional'], (1,))
        self.assertEqual(len(set(q for q, _ in r['queries'])), 2)
        r = f.challenge([(0,)], [[2, 1]], [[1, 2]], observe=lambda q: [123456])
        self.assertIsNone(r['provisional'])
        self.assertEqual(r['status'], 'no_fit')
        with self.assertRaises(ValueError):
            f.challenge([(1,)], [[1]], [[1]], observe=sorted, budget=-1)

    def test_api(self):
        r = f.solve([[2, 1], [4, 3]], [[1, 2], [3, 4]], depth=1,
                    observe=sorted, challenge_first=True)
        self.assertEqual(r['provisional'], (1,))
        self.assertTrue(all(len(p) <= 1 for p in [r['provisional']]))
        with self.assertRaises(ValueError):
            f.solve([[1]], [[2]], challenge_first=True)

    def test_budget(self):
        from axiom_loop.investigation.feedback_training import timed_update
        class Pass:
            def encode(self, x):
                return x
        x = np.eye(2)
        origin = f.Rank(Pass(), np.zeros(4))
        for mode in ('supervised', 'rloo', 'group'):
            trained, report = timed_update(origin, [(x, np.array([0., 1.]))], mode, .01, 3451)
            self.assertGreater(report['updates'], 0)
            self.assertGreater(trained.score(x)[1], trained.score(x)[0])
            self.assertFalse(origin.weights.any())
