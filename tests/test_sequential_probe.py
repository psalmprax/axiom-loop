import unittest
from axiom_loop.investigation.sequential_probe import deploy
from axiom_loop.research.verify import execute

class SequentialTests(unittest.TestCase):
    def test_two_stage(self):
        programs=[(p,) for p in (0,1,2,3,4,5,6,7)]
        queries=[(1,2),(3,2,1),(-1,0,3),(5,5,2)]
        known=[]
        for target in programs:
            known.clear()
            got=deploy(programs,queries,lambda q:known.append(q) or execute(target,q))
            self.assertEqual(len(set(known)),2)
            self.assertEqual(got['answer'],target)
            self.assertEqual(got['executions'],32)
        got=deploy(programs,queries,lambda q:(999999,))
        self.assertEqual(got['status'],'out_of_pool')
        self.assertIsNone(got['answer'])
