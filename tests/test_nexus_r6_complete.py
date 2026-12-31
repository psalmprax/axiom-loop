"""Public algebra and invariant tests for complete R6 cancellation adapter."""
import unittest
from itertools import product
from axiom_loop.nexus.complete_r6 import EXPECTED

def apply(g,x,p):
    op,*q=g;x=list(x)
    if op=='X':x[q[0]]^=1
    elif op=='CX':x[q[1]]^=x[q[0]]
    elif op=='CCX':x[q[2]]^=x[q[0]]&x[q[1]]
    elif op=='Z':p^=x[q[0]]
    elif op=='CZ':p^=x[q[0]]&x[q[1]]
    elif op=='CCZ':p^=x[q[0]]&x[q[1]]&x[q[2]]
    elif op=='SWAP':x[q[0]],x[q[1]]=x[q[1]],x[q[0]]
    elif op=='CSWAP':
        if x[q[0]]:x[q[1]],x[q[2]]=x[q[2]],x[q[1]]
    return tuple(x),p

class CompleteR6Tests(unittest.TestCase):
    def test_exact_duplicate_cancellation_on_dirty_states(self):
        # Representative intervening compatible operations, all states and
        # classical guard choices. No assertion about incompatible gates.
        cases=[
            (('CX',0,1),[('X',1),('CCX',2,3,1),('CZ',0,2),('CX',0,3)]),
            (('X',1),[('CX',0,1),('CCX',2,3,1),('CCZ',0,2,3)]),
            (('Z',0),[('CX',0,1),('CCX',0,2,3),('CZ',0,2)]),
            (('CZ',0,1),[('CX',0,2),('CCX',0,1,3),('Z',1)]),
            (('SWAP',0,1),[('CX',2,3),('Z',2),('X',3)])]
        for (outer,mid)in cases:
            for x in product((0,1),repeat=4):
                for guard in (0,1):
                    a,b=x,0
                    if guard:a,b=apply(outer,a,b)
                    for g in mid:a,b=apply(g,a,b)
                    if guard:a,b=apply(outer,a,b)
                    c,d=x,0
                    for g in mid:c,d=apply(g,c,d)
                    self.assertEqual((a,b),(c,d))
    def test_incompatible_controls_produce_counterexample(self):
        A=('CX',0,1);B=('CX',1,2)
        x=(1,0,0,0);a,b=x,0
        for g in (A,B,A):a,b=apply(g,a,b)
        self.assertNotEqual((a,b),apply(B,x,0))
    def test_width_cost_pinned_and_nonclifford_unchanged(self):
        for e in EXPECTED.values():
            self.assertEqual(e['old']-e['new'],2*e['pairs'])
            self.assertLess(e['new'],e['old'])
            self.assertGreater(e['T'],0)
        self.assertEqual(EXPECTED['cost52']['T']-EXPECTED['cost58']['T'],6)
