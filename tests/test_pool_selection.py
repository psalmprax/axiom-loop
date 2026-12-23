import unittest
from axiom_loop.investigation.pool_selection import select
from axiom_loop.research.verify import execute

class PoolTests(unittest.TestCase):
    def test_selection(self):
        x=[(3,2,1),(4,3,2),(5,4,3),(7,6,5),(9,8,7)]
        y=[sorted(q) for q in x]
        pool=[(0,),(1,)]
        r=select(x,y,pool,lambda q:sorted(q))
        self.assertEqual(r['answer'],(1,))
        self.assertEqual(len(r['labels']),2)
        r=select(x,y,pool,lambda q:[10000])
        self.assertEqual(r['status'],'unresolved')
        with self.assertRaises(ValueError):select(x,y,[(2,)],sorted)
