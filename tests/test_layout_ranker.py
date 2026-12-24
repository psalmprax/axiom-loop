from unittest import TestCase
from axiom_loop.investigation.layout_ranker import LayoutRanker


class RankTests(TestCase):
    def test_transfer(self):
        opts = [(1, 1, 0), (2, 0, 1), (4, 1, 1)]
        rows = [dict(device="cpu-a", shape=(w, n, 256),
                     times=list(zip(opts, [100, 30, 200])))
                for w in (64, 128, 256) for n in (12, 24, 48)]
        model = LayoutRanker(rows, "cpu-b")
        self.assertEqual(model.shortlist((128, 36, 512), opts, 1), [opts[1]])
        with self.assertRaises(ValueError):
            LayoutRanker(rows, "cpu-a")
        with self.assertRaises(ValueError):
            model.shortlist((128, 36, 512), opts, 4)
        rows[0]["times"][0] = (opts[0], float("nan"))
        with self.assertRaises(ValueError):
            LayoutRanker(rows, "cpu-b")
