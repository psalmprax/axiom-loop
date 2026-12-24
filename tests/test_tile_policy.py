from unittest import TestCase
from axiom_loop.investigation.tile_policy import TilePolicy


class TileTests(TestCase):
    def test_prior_exploration_and_reversal(self):
        p = TilePolicy(6, 3)
        a, b = (2, 2, 2), (3, 3)
        p.observe(a, .3, prior=True)
        self.assertEqual(p.propose([a, b]), a)
        p.observe(a, 2)
        self.assertGreater(p.prices()[1], 2000000)
        self.assertEqual(p.propose([a, b]), b)
        p.observe(b, .5)
        self.assertIsNone(p.propose([a, b]))
        self.assertLess(p.prices()[2], 3000000)

    def test_reject_bad_evidence(self):
        p = TilePolicy(5, 4)
        for plan, ratio in [((3,), 1), ((5,), 1), ((4, True), 1), ((3, 2), float("nan")),
                            ((4, 1), 0), ((2, 3), -1)]:
            with self.assertRaises(ValueError):
                p.observe(plan, ratio)
        self.assertEqual(p.prices(), [1000000, 2000000, 3000000, 4000000])

    def test_diversity_after_early_win(self):
        p = TilePolicy(48, 12)
        p.observe((1,)*48, 1)
        p.observe((6,)*8, .4)
        self.assertEqual(p.propose([(6,)*7+(3,3), (12,)*4]), (12,)*4)
