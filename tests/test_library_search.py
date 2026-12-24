import unittest
from axiom_loop.investigation.bridge import engine, propose
from axiom_loop.investigation.library_search import mine_macro_library
from axiom_loop.research.verify import execute


class LibrarySearchTests(unittest.TestCase):
    def test_mine_macros_and_diff_sorted_mitm(self):
        macros = mine_macro_library(seed=50501, n_wake=400, max_macros=12)
        self.assertEqual(len(macros), 12)
        self.assertTrue(all(2 <= len(m) <= 3 for m in macros))

        # Test exact diff (op 21) backward meet-in-the-middle on a program ending in diff + rev.
        prog = (4, 2, 21, 0)  # mul2; add1; diff; rev
        X = [[3, 1, 5, 2], [-2, 4, 0, 7, 1], [6, 2, 8, 1], [1, 1, 4, 9], [-3, 2, 5, 0]]
        Y = [execute(prog, r) for r in X]
        with engine() as exe:
            out = propose(exe, [(X, Y)], depth=6, width=48, budget=20000, bridge=True, mode=7, macros=macros)[0]
            self.assertTrue(out["fits"])
            for fit in out["fits"]:
                self.assertEqual([execute(fit, r) for r in X], Y)

    def test_row_relative_diff_join_with_width_one(self):
        # Width one prunes the explicit reverse prefix. The specialized
        # join must recover it before pruning, even with row-specific offsets.
        inputs = [
            [[10+i, 7+i, 4, 2*i] for i in range(5)],
            [[], [3], [4,2,1], [9,0,1,-1], [-3,1,7]],
            [[10**9,0,-10**9], [1], [2,4,5], [2,1,6], []],
        ]
        with engine() as exe:
            for program in ((0,21), (0,4,21)):
                for xs in (inputs if len(program)==2 else inputs[:2]):
                    ys=[execute(program,x) for x in xs]
                    report=propose(exe,[(xs,ys)],depth=len(program),width=1,
                                   budget=20000,mode=7)[0]
                    self.assertIn(program,report['fits'])
            xs=inputs[0]
            ys=[execute((0,21),x) for x in xs]
            plain,expanded=[propose(exe,[(xs,ys)],depth=2,width=1,budget=20000,
                                    mode=7,macros=m)[0] for m in ([],[(0,0)])]
            self.assertEqual(expanded['steps'],plain['steps']+2)
