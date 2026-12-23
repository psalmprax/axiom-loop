import unittest
import numpy as np
from axiom_loop.investigation.active_queries import (
    episode, leave_one_out, make_table, policy, recommend,
)


class QueryTests(unittest.TestCase):
    def test_allowed_support_and_guard(self):
        programs = [(9,), (8,)]
        self.assertIsNone(recommend(programs, [[0, 1], [-1, 0]]))
        self.assertEqual(recommend(programs, [[0, 1], [-2, 0]]), 1)
        with self.assertRaises(ArithmeticError):
            recommend(programs, [[2]], lambda *a: ((2, 1),))
        for bad in ([(True,)], [(24,)], [(8,)*26], [()]):
            with self.assertRaises(ValueError):
                make_table(bad, [[1]])
        with self.assertRaises(ValueError):
            make_table([(8,)], [[10**9]])

    def test_adaptive_observations(self):
        t = np.array([[0, 0, 1, 1], [1, 0, 0, 0], [1, 1, 1, 0]])
        for i in range(4):
            answer, _, queries, left = episode(t, lambda j: t[j, i], "minimax")
            self.assertEqual((answer, left), (i, 1))
            self.assertEqual(queries, [0, 1 if i < 2 else 2])
        with self.assertRaises(ValueError):
            episode(t, lambda j: 999, "minimax")

    def test_gradient_and_constant_rewards(self):
        g = np.arange(24, dtype=float).reshape(4, 6)
        np.testing.assert_array_equal(leave_one_out([1]*4, g), np.zeros(6))
        np.testing.assert_allclose(leave_one_out([0, 0, 1, 1], g), [4]*6)
        x = np.eye(6)
        w = np.arange(6)*.1
        delta = 1e-6
        numeric = [(np.log(policy(x, w+e*delta)[1])-np.log(policy(x, w-e*delta)[1]))/(2*delta)
                   for e in x]
        np.testing.assert_allclose(numeric, x[1]-policy(x, w)@x, atol=1e-8)
        with self.assertRaises(ValueError):
            leave_one_out([1], g[:1])


if __name__ == "__main__":
    unittest.main()
