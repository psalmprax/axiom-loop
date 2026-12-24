import unittest
from axiom_loop.investigation.bridge import engine, propose
from axiom_loop.investigation.guided_blind import state_goal_features, train_guided_weights


class GuidedBlindTests(unittest.TestCase):
    def test_train_and_native_mode5_mode6(self):
        weights = train_guided_weights(seed=40401, n_traj=120, max_depth=10, steps=40)
        self.assertEqual(len(weights), 6)
        self.assertEqual(len(weights[0]), 32)
        self.assertEqual(len(weights[4]), 24)
        X = [(3, 1, 2), (9, -1, 0), (5, 4), (7, 2, 7), (-1, 3, -4)]
        Y = [sorted(x) for x in X]
        f = state_goal_features([list(r) for r in X], [list(r) for r in Y], 0, 10)
        self.assertEqual(f.shape, (16,))
        with engine() as exe:
            for mode in (5, 6):
                out = propose(exe, [(X, Y)], depth=2, width=48, budget=15000, bridge=True, mode=mode, weights=weights)[0]
                self.assertIn((1,), out["fits"])
                self.assertLessEqual(out["steps"], 15000)
