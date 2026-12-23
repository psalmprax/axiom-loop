import unittest
from axiom_loop.investigation.segments import engine,reconstruct
from axiom_loop.research.verify import execute


class TraceTests(unittest.TestCase):
    def test_reconstruct_and_limits(self):
        rows=[[v,4,-2,3,v] for v in range(-4,5)]
        panels=[rows]
        pieces=[(23,0,2),(4,7,3),(18,1,16),(2,6,0),(23,19,17),(5,9,2),(2,0,1),(3,2,6),(7,)]
        for p in pieces:
            panels.append([execute(p,t) for t in panels[-1]])
        with engine() as exe:
            r=reconstruct(exe,panels,[len(p) for p in pieces])
            self.assertEqual(r['intermediate_labels'],72)
            self.assertLessEqual(len(r['answer']),25)
            self.assertEqual([execute(r['answer'],q) for q in rows],panels[-1])
            r=reconstruct(exe,panels[:2],[3],budget=1)
            self.assertEqual(r['status'],'unresolved')
            with self.assertRaises(ValueError):reconstruct(exe,panels,[5]*9)
            with self.assertRaises(ValueError):reconstruct(exe,[rows,rows[:-1]],[3])
