"""Cross-project tests. The main query experiments remain usable without GTC."""
from pathlib import Path
import sys
import unittest
import numpy as np

try:
    import axiom_gtc.adaptive_design
    import dsl
except ImportError:
    READY = False
else:
    READY = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
    from bench_query_transfer import choose
    from bench_query_support import structural
    from axiom_loop.investigation.active_queries import make_table


@unittest.skipUnless(READY, "requires NNPS and GTC on PYTHONPATH")
class TransferTests(unittest.TestCase):
    def test_duplicates_and_adaptation(self):
        t = np.array([[0, 0, 0, 1, 1], [1, 1, 0, 0, 0], [1, 1, 1, 1, 0]])
        for i in range(5):
            seen = []
            def answer(j):
                seen.append(j)
                return t[j, i]
            choice, actions, status = choose(t, answer, "adaptive", "numpy")
            self.assertEqual(choice, 0 if i == 1 else i)
            self.assertEqual(seen, actions)
            self.assertEqual(len(actions), 2)
            self.assertEqual(status, "guaranteed_on_pool")

    def test_alias_and_bounds(self):
        t = np.zeros((4, 3), dtype=int)
        self.assertEqual(choose(t, lambda j: self.fail(), "adaptive", "numpy"), (0, [], "constant"))
        t = np.arange(65).reshape(1,-1)
        self.assertEqual(choose(t, lambda j: 30, "adaptive", "numpy"), (30, [0], "over_budget"))
        with self.assertRaises(ValueError):
            choose(t[:, :8], lambda j: 99, "adaptive", "numpy")

    def test_support(self):
        self.assertEqual(len(set(structural())), 16)
        for a,b in [((12,11,15),(11,12)), ((23,12,10),(10,12))]:
            t = make_table([a,b], structural())
            self.assertTrue(np.any(t[:, 0] != t[:, 1]))
            self.assertEqual(choose(t, lambda j: t[j,1], "adaptive", "numpy")[0], 1)


if __name__ == "__main__":
    unittest.main()
